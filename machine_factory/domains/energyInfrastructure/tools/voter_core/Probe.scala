// TEST_ONLY current-source core classification; not service or admission authority.
package energyprobe
import java.nio.file.{Files,Paths}
import io.circe.Json
import io.circe.parser.parse
import com.realityengine.services.MachineLoader
import com.realityengine.engine.PerceptualSpaceRuntime
object Probe {
 def main(args:Array[String]):Unit={
  require(args.length==4)
  require(Paths.get(classOf[PerceptualSpaceRuntime].getProtectionDomain.getCodeSource.getLocation.toURI).toRealPath()==Paths.get(args(3)).toRealPath())
  require(Paths.get(MachineLoader.getClass.getProtectionDomain.getCodeSource.getLocation.toURI).toRealPath()==Paths.get(args(3)).toRealPath())
  val raw=Files.readString(Paths.get(args(0)))
  val cases=parse(Files.readString(Paths.get(args(1)))).toOption.get.hcursor.get[Vector[Json]]("cases").toOption.get
  val results=cases.map{ fixture=>
   val c=fixture.hcursor;val input=c.get[Vector[Double]]("input").toOption.get;val seed=c.get[Vector[Double]]("seedOutput").toOption.get
   require(input.length==32&&seed.length==16)
   val runtime=new PerceptualSpaceRuntime(98032);require(parse(raw).toOption.get.hcursor.downField("machine").get[String]("id").toOption.get=="ENI_EXT_ObservationQualification");val machine=MachineLoader.loadFromJson(raw,Some("test-only-voter-core-candidate"));require(machine.id=="test-only-voter-core-candidate");runtime.addMachine(machine)
   val frame=Vector.fill(97984)(0.0)++input++seed
   val step=runtime.processImmediate(frame)
   Json.obj("id"->Json.fromString(c.get[String]("id").toOption.get),"output"->Json.arr(step.perceptualSpace.slice(98016,98032).map(Json.fromDoubleOrNull):_*))
  }
  Files.writeString(Paths.get(args(2)),Json.obj("voter"->Json.fromString("scala"),"cases"->Json.arr(results:_*)).noSpaces)
  System.exit(0)
 }
}
