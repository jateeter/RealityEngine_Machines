package energyprobe
import java.nio.file.{Files,Paths}
import io.circe.Json
import io.circe.parser.parse
import com.realityengine.engine.PerceptualSpaceRuntime
import com.realityengine.services.MachineLoader
import com.realityengine.perception.engine.PerceptionEngine
import com.realityengine.perception.models.{SensorSourceConfig,Region}
import energygate.ObservationGate
object Probe {
 def main(args:Array[String]):Unit={
  require(args.length==4)
  for(cls<-List(classOf[PerceptualSpaceRuntime],classOf[PerceptionEngine],classOf[ObservationGate],MachineLoader.getClass))
   require(Paths.get(cls.getProtectionDomain.getCodeSource.getLocation.toURI).toRealPath()==Paths.get(args(3)).toRealPath())
  val raw=Files.readString(Paths.get(args(0)))
  val cases=parse(Files.readString(Paths.get(args(1)))).toOption.get.hcursor.get[Vector[Json]]("cases").toOption.get
  val rows=cases.map{fixture=>
   val c=fixture.hcursor;val key=c.get[String]("id").toOption.get;val id=c.get[String]("scenario").getOrElse(key);var frame=c.get[Vector[Double]]("input").toOption.get;val held=c.get[Vector[Double]]("held").toOption.get
   val ttl=if(id=="source-ttl-expired")50L else 30000L;val realClock=id.startsWith("real-");val lease=if(realClock)1000L else if(id=="source-ttl-expired")20L else 100L
   var clock=100L;var owners=0;var callbacks=0
   val pe=new PerceptionEngine(98032);val re=new PerceptualSpaceRuntime(98032);val machine=MachineLoader.loadFromJson(raw,Some("test-only-voter-gate"));re.addMachine(machine)
   pe.addSource(SensorSourceConfig("energy.source","energy.source",Region(97984,32),false,"energy.sensor",Vector.empty,None,ttl))
   def owner():Boolean={owners+=1;if(id=="real-owner-delay"&&owners==2)Thread.sleep(1050);id!="owner-denied"&&(id!="owner-lost-at-use"||owners==1)}
   def create()=new ObservationGate(pe,re,machine.id,"epoch","revision",ttl,lease,()=>owner(),()=>if(realClock)System.nanoTime()/1000000L else clock)
   var gate=create()
   if(id=="revoked")gate.revoke();if(id=="short-frame")frame=frame.dropRight(1);if(id=="nonbinary")frame=frame.updated(17,0.5)
   var ingested=id!="never-fed"&&gate.ingest(if(id=="wrong-epoch")"wrong" else "epoch",if(id=="wrong-revision")"wrong" else "revision",frame)
   if(id=="zero-after-eligible"){require(gate.consume("epoch","revision")(()=>callbacks+=1));frame=Vector.fill(32)(0.0);ingested=gate.ingest("epoch","revision",frame)}
   if(Set("lease-expired","fresh-after-expiry")(id))clock=200
   if(id=="clock-regressed")clock=99
   if(id=="paused")pe.deactivateSource("energy.source")
   if(id=="removed")pe.removeSource("energy.source")
   if(id=="value-mutated")pe.updateSensorValue("energy.sensor",held)
   if(Set("sensor-alias","active-overlap")(id)){
    val sensor=if(id=="sensor-alias")"energy.sensor" else "other.sensor"
    pe.addSource(SensorSourceConfig("other","other",Region(97984,32),false,sensor,Vector.empty,None,ttl))
    if(id=="active-overlap")pe.updateSensorValue(sensor,held)
   }
   if(id=="composition-mutated"){pe.setOsreFold(Map(97984+17->"or"));pe.updateFromPerceptualSpace(Vector.fill(98032)(0.0).updated(97984+17,1.0))}
   if(id=="restarted")gate=create()
   if(id=="bad-ingress-clears-lease")ingested=gate.ingest("wrong","revision",frame)
   if(id=="revoked-cannot-reingest"){gate.revoke();ingested=gate.ingest("epoch","revision",frame)}
   if(id=="source-ttl-expired")Thread.sleep(80)
   if(Set("real-expired","real-fresh-recovery")(id))Thread.sleep(1050)
   val first=gate.consume("epoch","revision")(()=>callbacks+=1);var second=false
   if(id=="repeat-live")second=gate.consume("epoch","revision")(()=>callbacks+=1)
   if(id=="fresh-after-expiry"){clock=201;gate.ingest("epoch","revision",frame);second=gate.consume("epoch","revision")(()=>callbacks+=1)}
   if(id=="real-fresh-recovery"){gate.ingest("epoch","revision",frame);second=gate.consume("epoch","revision")(()=>callbacks+=1)}
   Json.obj("id"->Json.fromString(key),"output"->Json.arr((Vector(ingested,first,second).map(b=>Json.fromInt(if(b)1 else 0))++Vector.fill(13)(Json.fromInt(0))):_*))
  }
  Files.writeString(Paths.get(args(2)),Json.obj("voter"->Json.fromString("scala"),"cases"->Json.arr(rows:_*)).noSpaces);System.exit(0)
 }
}
