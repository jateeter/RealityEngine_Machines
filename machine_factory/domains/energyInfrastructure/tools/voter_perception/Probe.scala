package energyprobe
import java.nio.file.{Files,Paths}
import io.circe.Json
import io.circe.parser.parse
import com.realityengine.engine.PerceptualSpaceRuntime
import com.realityengine.services.MachineLoader
import com.realityengine.perception.engine.PerceptionEngine
import com.realityengine.perception.models.{SensorSourceConfig,Region}
object Probe {
 def main(args:Array[String]):Unit={
  require(args.length==4)
  for(cls<-List(classOf[PerceptualSpaceRuntime],classOf[PerceptionEngine],MachineLoader.getClass))require(Paths.get(cls.getProtectionDomain.getCodeSource.getLocation.toURI).toRealPath()==Paths.get(args(3)).toRealPath())
  val raw=Files.readString(Paths.get(args(0)));val fixtures=parse(Files.readString(Paths.get(args(1)))).toOption.get.hcursor.get[Vector[Json]]("cases").toOption.get
  val rows=fixtures.map{fixture=>
   val c=fixture.hcursor;val id=c.get[String]("id").toOption.get;val frame=c.get[Vector[Double]]("input").toOption.get;require(frame.length==32)
   val pe=new PerceptionEngine(98032);val ttl=if(Set("ttl-expired","refreshed")(id))50L else 30000L
   pe.addSource(SensorSourceConfig("energy.source","energy.source",Region(97984,32),false,"energy.sensor",Vector.empty,None,ttl))
   if(id!="never-fed")pe.updateSensorValue("energy.sensor",frame)
   if(id=="paused")pe.deactivateSource("energy.source");if(id=="removed")pe.removeSource("energy.source")
   if(Set("ttl-expired","refreshed")(id))Thread.sleep(80)
   if(id=="refreshed")pe.updateSensorValue("energy.sensor",frame)
   val current=pe.reportedSources.find(_.id=="energy.source");val assembled=pe.assembleVector();val slice=assembled.slice(97984,98016)
   var bits=Vector(current.nonEmpty,current.exists(_.active),slice==frame,slice.forall(_==0)).map(b=>if(b)1 else 0)
   if(c.get[Boolean]("bridgeClassifier").getOrElse(false)){
    val re=new PerceptualSpaceRuntime(98032);re.addMachine(MachineLoader.loadFromJson(raw,Some("test-only-pe-bridge")))
    val space=re.processImmediate(assembled).perceptualSpace
    require(space.slice(98019,98032).forall(_==0));require(space.slice(98016,98019).forall(v=>v==0||v==1));bits=bits++space.slice(98016,98019).map(_.toInt)
   }
   Json.obj("id"->Json.fromString(id),"output"->Json.arr((bits++Vector.fill(16-bits.length)(0)).map(Json.fromInt):_*))
  }
  Files.writeString(Paths.get(args(2)),Json.obj("voter"->Json.fromString("scala"),"cases"->Json.arr(rows:_*)).noSpaces);System.exit(0)
 }
}
