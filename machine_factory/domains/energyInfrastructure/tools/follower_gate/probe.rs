// Native PE/RE cores under a project-local TEST_ONLY gate. No listener or authority.
use axum::{body::{Body,to_bytes},http::Request,Router};
use reality_engine::{Engine,app,pe::{PerceptionEngine,energy_test_router}};
use serde_json::{Value,json};use tower::ServiceExt;use std::sync::{Arc,atomic::{AtomicUsize,Ordering},RwLock};
async fn call(router:&Router,method:&str,path:&str,body:Value)->Value{
 let response=router.clone().oneshot(Request::builder().method(method).uri(path).header("content-type","application/json").body(Body::from(body.to_string())).unwrap()).await.unwrap();
 assert!(response.status().is_success(),"{} {}: {}",method,path,response.status());serde_json::from_slice(&to_bytes(response.into_body(),16777216).await.unwrap()).unwrap()
}
fn nums(v:&Value)->Vec<f64>{v.as_array().unwrap().iter().map(|x|x.as_f64().unwrap()).collect()}
struct Gate{native:Arc<RwLock<PerceptionEngine>>,pe:Router,re:Router,machine:String,ttl:i64,lease:i64,clock:i64,seen:Option<i64>,issued:Option<i64>,accepted:Vec<f64>,stamp:Value,revoked:bool,owner:Box<dyn FnMut()->bool>}
impl Gate{
 fn tick(&mut self)->bool{if self.clock<0||self.seen.map(|n|self.clock<n).unwrap_or(false){self.issued=None;return false}self.seen=Some(self.clock);true}
 fn revoke(&mut self){self.revoked=true;self.issued=None;}
 async fn source(&self)->Option<Value>{
  let state=call(&self.pe,"GET","/api/sources",json!({})).await;let mut found=None;
  for s in state["sources"].as_array().unwrap(){
   if s["id"]=="energy.source"{found=Some(s.clone());continue}
   let offset=s["region"]["offset"].as_i64().unwrap();let length=s["region"]["length"].as_i64().unwrap();let overlap=offset<98016&&97984<offset+length;
   if s["sensorId"]=="energy.sensor"||(s["active"]==true&&overlap){return None}
  }
  let s=found?;if s["type"]!="sensor"||s["sensorId"]!="energy.sensor"||s["region"]["offset"]!=97984||s["region"]["length"]!=32||s["ttlMs"]!=self.ttl{return None}Some(s)
 }
 async fn fresh(&self)->bool{
  if !self.issued.map(|i|self.clock>=i&&self.clock-i<self.lease).unwrap_or(false){return false}
  match self.source().await{Some(s)=>s["active"]==true&&s["lastUpdated"]==self.stamp&&nums(&s["lastValue"])==self.accepted,None=>false}
 }
 async fn ingest(&mut self,epoch:&str,revision:&str,frame:Vec<f64>)->bool{
  self.issued=None;if self.revoked||epoch!="epoch"||revision!="revision"||frame.len()!=32||!frame.iter().all(|x|*x==0.0||*x==1.0){return false}
  if !self.tick()||self.source().await.is_none(){return false}
  call(&self.pe,"POST","/api/sensors/energy.sensor",json!({"values":frame})).await;
  match self.source().await{Some(s) if s["active"]==true&&!s["lastUpdated"].is_null()&&nums(&s["lastValue"])==frame=>{self.accepted=frame;self.stamp=s["lastUpdated"].clone();self.issued=Some(self.clock);true},_=>false}
 }
 async fn consume(&mut self,epoch:&str,revision:&str,simulate:&mut dyn FnMut())->bool{
  if self.revoked||epoch!="epoch"||revision!="revision"{return false}if !(self.owner)(){self.revoke();return false}
  if !self.tick()||!self.fresh().await{self.issued=None;return false}
  let state=call(&self.pe,"GET","/api/state",json!({})).await;let assembled=nums(&state["assembledVector"]);
  if assembled[97984..98016]!=self.accepted{self.issued=None;return false}
  let response=call(&self.re,"POST","/api/perceive",json!({"vector":assembled,"includePerceptualSpace":true,"includeMachineResults":true})).await;
  PerceptionEngine::energy_test_osre(&self.native,nums(&response["perceptualSpace"]),false).await;
  let r=&response["machineResults"][&self.machine];let mut eligible=vec![0.0;16];eligible[2]=1.0;
  if r["outputVector"].as_array().is_none()||r["mergedOutputVector"].as_array().is_none()||nums(&r["outputVector"])!=eligible||nums(&r["mergedOutputVector"])!=eligible{return false}
  if !self.tick()||!self.fresh().await{self.issued=None;return false}if !(self.owner)(){self.revoke();return false}if !self.tick()||!self.fresh().await{self.issued=None;return false}simulate();true
 }
}
fn source(id:&str,sensor:&str,ttl:i64)->Value{json!({"id":id,"name":id,"type":"sensor","sensorId":sensor,"active":false,"region":{"offset":97984,"length":32},"ttlMs":ttl})}
fn make_gate(native:Arc<RwLock<PerceptionEngine>>,pe:Router,re:Router,machine:String,ttl:i64,lease:i64,id:String,owners:Arc<AtomicUsize>)->Gate{
 Gate{native,pe,re,machine,ttl,lease,clock:100,seen:None,issued:None,accepted:Vec::new(),stamp:Value::Null,revoked:false,owner:Box::new(move||{let n=owners.fetch_add(1,Ordering::SeqCst)+1;id!="owner-denied"&&(id!="owner-lost-at-use"||n==1)})}
}
#[tokio::main]async fn main(){
 let a:Vec<String>=std::env::args().collect();assert_eq!(a.len(),4);let machine:Value=serde_json::from_str(&std::fs::read_to_string(&a[1]).unwrap()).unwrap();let fixtures:Value=serde_json::from_str(&std::fs::read_to_string(&a[2]).unwrap()).unwrap();let mut rows=Vec::new();
 for c in fixtures["cases"].as_array().unwrap(){
  let id=c.get("scenario").and_then(|s|s.as_str()).unwrap_or(c["id"].as_str().unwrap());let mut frame=nums(&c["input"]);let held=nums(&c["held"]);assert_eq!(frame.len(),32);assert_eq!(held.len(),32);
  let native=Arc::new(RwLock::new(PerceptionEngine::new(98032)));let pe=energy_test_router(native.clone());let re=app(Engine::new(98032));call(&re,"POST","/api/machines",machine.clone()).await;
  let ttl=if id=="source-ttl-expired"{50}else{30000};let lease=if id=="source-ttl-expired"{20}else{100};call(&pe,"POST","/api/sources",source("energy.source","energy.sensor",ttl)).await;
  let mut callbacks=0;let mut callback=||{callbacks+=1;};let owners=Arc::new(AtomicUsize::new(0));let make=||make_gate(native.clone(),pe.clone(),re.clone(),machine["machine"]["id"].as_str().unwrap().to_string(),ttl,lease,id.to_string(),owners.clone());let mut g=make();
  if id=="revoked"{g.revoke()}if id=="short-frame"{frame.pop();}if id=="nonbinary"{frame[17]=0.5;}
  let mut ingested=id!="never-fed"&&g.ingest(if id=="wrong-epoch"{"wrong"}else{"epoch"},if id=="wrong-revision"{"wrong"}else{"revision"},frame.clone()).await;
  if id=="zero-after-eligible"{assert!(g.consume("epoch","revision",&mut callback).await);frame=vec![0.0;32];ingested=g.ingest("epoch","revision",frame.clone()).await;}
  if id=="lease-expired"||id=="fresh-after-expiry"{g.clock=200;}if id=="clock-regressed"{g.clock=99;}
  if id=="paused"{call(&pe,"PATCH","/api/sources/energy.source",json!({"active":false})).await;}if id=="removed"{call(&pe,"DELETE","/api/sources/energy.source",json!({})).await;}
  if id=="value-mutated"{call(&pe,"POST","/api/sensors/energy.sensor",json!({"values":held})).await;}
  if id=="sensor-alias"||id=="active-overlap"{let sensor=if id=="sensor-alias"{"energy.sensor"}else{"other.sensor"};call(&pe,"POST","/api/sources",source("other",sensor,ttl)).await;if id=="active-overlap"{call(&pe,"POST","/api/sensors/other.sensor",json!({"values":held})).await;}}
  if id=="composition-mutated"{let mut seed=vec![0.0;98032];seed[98001]=1.0;PerceptionEngine::energy_test_osre(&native,seed,true).await;}
  if id=="restarted"{g=make();}if id=="bad-ingress-clears-lease"{ingested=g.ingest("wrong","revision",frame.clone()).await;}if id=="revoked-cannot-reingest"{g.revoke();ingested=g.ingest("epoch","revision",frame.clone()).await;}
  if id=="source-ttl-expired"{tokio::time::sleep(std::time::Duration::from_millis(80)).await;}
  let first=g.consume("epoch","revision",&mut callback).await;let mut second=false;
  if id=="repeat-live"{second=g.consume("epoch","revision",&mut callback).await;}if id=="fresh-after-expiry"{g.clock=201;g.ingest("epoch","revision",frame).await;second=g.consume("epoch","revision",&mut callback).await;}
  let expected_callbacks=first as i32+second as i32+if id=="zero-after-eligible"{1}else{0};assert_eq!(callbacks,expected_callbacks);
  let mut output=vec![ingested as i32,first as i32,second as i32];output.resize(16,0);rows.push(json!({"id":c["id"],"output":output}));
 }std::fs::write(&a[3],json!({"follower":"rust","cases":rows}).to_string()).unwrap();
}
