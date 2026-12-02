// Factory-only single-owner gate. The owner callback is required, not network authentication.
package energygate
import com.realityengine.engine.PerceptualSpaceRuntime
import com.realityengine.perception.engine.PerceptionEngine
import com.realityengine.perception.models.SensorSourceConfig
final class ObservationGate(pe:PerceptionEngine,re:PerceptualSpaceRuntime,machineId:String,
 epoch:String,revision:String,ttl:Long,lease:Long,owner:()=>Boolean,clock:()=>Long=()=>System.nanoTime()/1000000L){
 require(epoch.nonEmpty&&revision.nonEmpty&&ttl>0&&lease>0&&lease<=ttl&&lease<=3600000&&owner!=null&&clock!=null)
 private var seen:Option[Long]=None;private var issued:Option[Long]=None;private var stamp:Option[Long]=None
 private var accepted=Vector.empty[Double];private var revoked=false
 private val eligible=Vector(0.0,0.0,1.0)++Vector.fill(13)(0.0)
 private def tick():Option[Long]={val n=clock();if(n<0||seen.exists(n<_)){issued=None;None}else{seen=Some(n);Some(n)}}
 private def source:Option[SensorSourceConfig]=pe.getSource("energy.source").collect{case s:SensorSourceConfig if s.sensorId=="energy.sensor"&&s.region.offset==97984&&s.region.length==32&&s.ttlMs==ttl=>s}.filter{_=>
  !pe.getSources.exists(s=>s.id!="energy.source"&&((s match{case x:SensorSourceConfig=>x.sensorId=="energy.sensor";case _=>false})||(s.active&&s.region.offset<98016&&97984<s.region.offset+s.region.length)))
 }
 private def fresh(n:Long):Boolean=issued.exists(i=>n>=i&&n-i<lease)&&source.exists(s=>s.lastUpdated==stamp&&s.lastValue==accepted&&pe.reportedSources.exists(x=>x.id==s.id&&x.active))
 def revoke():Unit=synchronized{revoked=true;issued=None}
 def ingest(e:String,r:String,frame:Vector[Double]):Boolean=synchronized{
  issued=None
  if(revoked||e!=epoch||r!=revision||frame.length!=32|| !frame.forall(v=>v==0.0||v==1.0))return false
  val n=tick();if(n.isEmpty||source.isEmpty|| !pe.updateSensorValue("energy.sensor",frame))return false
  source match{case Some(s) if s.lastUpdated.nonEmpty&&s.lastValue==frame&&pe.reportedSources.exists(x=>x.id==s.id&&x.active)=>accepted=frame;stamp=s.lastUpdated;issued=n;true;case _=>false}
 }
 def consume(e:String,r:String)(simulate:()=>Unit):Boolean=synchronized{
  if(revoked||e!=epoch||r!=revision)return false
  if(!owner()){revoke();return false}
  val n=tick();if(n.isEmpty|| !fresh(n.get)){issued=None;return false}
  val assembled=pe.assembleVector();if(assembled.slice(97984,98016)!=accepted){issued=None;return false}
  val step=re.processImmediate(assembled);pe.updateFromPerceptualSpace(step.perceptualSpace)
  if(!step.machineResults.get(machineId).exists(x=>x.outputVector.contains(eligible)&&x.mergedOutputVector.contains(eligible)))return false
  val after=tick();if(after.isEmpty|| !fresh(after.get)){issued=None;return false}
  if(!owner()){revoke();return false}
  val last=tick();if(last.isEmpty|| !fresh(last.get)){issued=None;return false}
  simulate();true
 }
}
