package energybridge
import java.io.{DataInputStream,DataOutputStream}
import java.nio.file.{Files,Paths}
import java.security.MessageDigest
import javax.net.ssl.SSLSocket
import io.circe.Json
import io.circe.parser.parse
import com.realityengine.tls.LaneTls
import com.realityengine.engine.PerceptualSpaceRuntime
import com.realityengine.services.MachineLoader
import com.realityengine.perception.engine.PerceptionEngine
import com.realityengine.perception.models.{SensorSourceConfig,Region}
import energygate.ObservationGate
object Worker {
 def main(args:Array[String]):Unit=try{run(args)}catch{case _:Throwable=>System.err.println("Native worker refused");System.exit(1)}
 private def run(args:Array[String]):Unit={
  require(args.length==1)
  val cfg=parse(Files.readString(Paths.get(args(0)))).toOption.get.hcursor
  val material=cfg.downField("material");val profile=cfg.downField("profile").downField("tls")
  val suites=profile.get[Vector[String]]("cipherSuites").toOption.get.toArray
  val groups=(profile.downField("keyExchangeGroups").get[Vector[String]]("preferred").toOption.get++profile.downField("keyExchangeGroups").get[Vector[String]]("fallback").toOption.get).toArray
  val settings=LaneTls.Settings(material.get[String]("cert").toOption.get,material.get[String]("key").toOption.get,material.get[String]("ca").toOption.get,material.get[String]("crl").toOption)
  val socket=LaneTls.serverContext(settings).getSocketFactory.createSocket("127.0.0.1",cfg.get[Int]("port").toOption.get).asInstanceOf[SSLSocket]
  socket.setTcpNoDelay(true);socket.setSoTimeout(8000);socket.setEnabledProtocols(Array("TLSv1.3"));socket.setEnabledCipherSuites(suites)
  val params=socket.getSSLParameters;params.setEndpointIdentificationAlgorithm("HTTPS");params.setNamedGroups(groups);socket.setSSLParameters(params);socket.startHandshake()
  val actual=MessageDigest.getInstance("SHA-256").digest(socket.getSession.getPeerCertificates.head.getEncoded).map(b=>f"${b&255}%02x").mkString
  require(actual==cfg.get[String]("serverPin").toOption.get&&socket.getSession.getProtocol=="TLSv1.3"&&suites.contains(socket.getSession.getCipherSuite))
  val in=new DataInputStream(socket.getInputStream);val out=new DataOutputStream(socket.getOutputStream)
  def receive():Json={val n=in.readInt();require(n>=2&&n<=65536);val b=new Array[Byte](n);in.readFully(b);parse(new String(b,"UTF-8")).toOption.get}
  def send(j:Json):Unit={val b=j.noSpaces.getBytes("UTF-8");require(b.length<=65536);out.writeInt(b.length);out.write(b);out.flush()}
  val epoch=cfg.get[String]("epoch").toOption.get;val revision=cfg.get[String]("revision").toOption.get;val lease=cfg.get[Long]("leaseMs").toOption.get
  send(Json.obj("kind"->Json.fromString("HELLO"),"worker"->Json.fromString("scala"),"token"->Json.fromString(cfg.get[String]("token").toOption.get),"epoch"->Json.fromString(epoch),"revision"->Json.fromString(revision),"leaseMs"->Json.fromLong(lease)))
  require(receive().hcursor.get[String]("kind").toOption.get=="READY")
  val pe=new PerceptionEngine(98032);val re=new PerceptualSpaceRuntime(98032)
  val raw=Files.readString(Paths.get(cfg.get[String]("candidate").toOption.get));require(parse(raw).toOption.get.hcursor.downField("machine").get[String]("id").toOption.get=="ENI_EXT_ObservationQualification")
  val machine=MachineLoader.loadFromJson(raw,Some("test-only-authenticated-worker"));re.addMachine(machine)
  pe.addSource(SensorSourceConfig("energy.source","energy.source",Region(97984,32),false,"energy.sensor",Vector.empty,None,30000))
  var commandId=0;var check=0;var callbacks=0;var ownerDenied=false;var revoked=false
  var observed=0L;var uncertainty=0L;var maxAge=0L
  def sampleFresh:Boolean={val n=System.currentTimeMillis();observed>0&&n>=observed&&n-observed+uncertainty<=maxAge}
  def owner():Boolean={
   check+=1;send(Json.obj("kind"->Json.fromString("OWNER_CHECK"),"id"->Json.fromInt(commandId),"check"->Json.fromInt(check)))
   val verdict=receive().hcursor;require(verdict.keys.get.toSet==Set("kind","id","check","active")&&verdict.get[String]("kind").toOption.get=="OWNER_VERDICT"&&verdict.get[Int]("id").toOption.get==commandId&&verdict.get[Int]("check").toOption.get==check)
   val active=verdict.get[Boolean]("active").toOption.get;ownerDenied=ownerDenied|| !active;if(!active)revoked=true;active&&sampleFresh
  }
  val gate=new ObservationGate(pe,re,machine.id,epoch,revision,30000,lease,()=>owner())
  def result(ingested:Boolean,invoked:Boolean,reason:String)=Json.obj("ingested"->Json.fromBoolean(ingested),"simulationInvoked"->Json.fromBoolean(invoked),"reason"->Json.fromString(reason),"simulationCallbacks"->Json.fromInt(callbacks),"nativePeCoreSourceRegistered"->Json.True,"acceptedDomainSourceActivationPerformed"->Json.False,"controlAction"->Json.fromString("DENY"),"behavioralCasesRun"->Json.fromInt(0))
  try{
   while(true){
    val msg=receive().hcursor;val next=msg.get[Int]("id").toOption.get;require(next==commandId+1);commandId=next;check=0;ownerDenied=false
    val kind=msg.get[String]("kind").toOption.get
    val response=kind match {
     case "REVOKE"=>require(msg.keys.get.toSet==Set("kind","id"));gate.revoke();revoked=true;result(false,false,"WRITER_REVISION_OR_CALLBACK_DENIED")
     case "DELIVER"=>
      require(msg.keys.get.toSet==Set("kind","id","frame","observedAtMs","uncertaintyMs","maxAgeMs"))
      val frame=msg.get[Vector[Double]]("frame").toOption.get
      observed=msg.get[Long]("observedAtMs").toOption.get;uncertainty=msg.get[Long]("uncertaintyMs").toOption.get;maxAge=msg.get[Long]("maxAgeMs").toOption.get
      val n=System.currentTimeMillis()
      if(revoked||observed<=0||uncertainty<0||uncertainty>100||maxAge<1||maxAge>3600000||n<observed||n-observed+uncertainty+lease>maxAge){gate.revoke();revoked=true;result(false,false,"SAMPLE_TOO_OLD_FOR_LEASE")}
      else{val accepted=gate.ingest(epoch,revision,frame);val invoked=accepted&&gate.consume(epoch,revision)(()=>callbacks+=1)
       result(accepted,invoked,if(ownerDenied)"OWNER_OR_SAMPLE_INVALID_AT_USE" else if(invoked)"LOCAL_SIMULATION_ONLY_NOT_COMMAND_AUTHORIZATION" else if(!accepted)"NATIVE_INGRESS_REFUSED" else "CURRENT_FRAME_NOT_ELIGIBLE")}
     case "ATTEMPT"=>
      require(msg.keys.get.toSet==Set("kind","id"));val invoked=observed>0&&gate.consume(epoch,revision)(()=>callbacks+=1)
      result(false,invoked,if(ownerDenied)"OWNER_INVALID_AT_USE" else if(invoked)"LOCAL_SIMULATION_ONLY_NOT_COMMAND_AUTHORIZATION" else if(revoked)"WRITER_REVISION_OR_CALLBACK_DENIED" else "SOURCE_OR_LEASE_INVALID")
     case _=>throw new IllegalArgumentException("Unknown native command")
    }
    send(Json.obj("kind"->Json.fromString("RESULT"),"id"->Json.fromInt(commandId),"result"->response))
   }
  }finally{gate.revoke();socket.close()}
 }
}
