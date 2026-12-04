// Native PE/RE cores under a project-local TEST_ONLY gate. No listener or authority.
use axum::{body::{Body,to_bytes},http::Request,Router};
use reality_engine::{Engine,app,pe::{PerceptionEngine,energy_test_router}};
use serde_json::{Value,json};use tower::ServiceExt;use std::sync::{Arc,atomic::{AtomicUsize,Ordering},RwLock};
async fn call(router:&Router,method:&str,path:&str,body:Value)->Value{
 let response=router.clone().oneshot(Request::builder().method(method).uri(path).header("content-type","application/json").body(Body::from(body.to_string())).unwrap()).await.unwrap();
 assert!(response.status().is_success(),"{} {}: {}",method,path,response.status());serde_json::from_slice(&to_bytes(response.into_body(),16777216).await.unwrap()).unwrap()
}
fn nums(v:&Value)->Vec<f64>{v.as_array().unwrap().iter().map(|x|x.as_f64().unwrap()).collect()}
struct Gate{native:Arc<RwLock<PerceptionEngine>>,pe:Router,re:Router,machine:String,epoch:String,revision:String,now:Option<Box<dyn Fn()->i64>>,ttl:i64,lease:i64,clock:i64,seen:Option<i64>,issued:Option<i64>,accepted:Vec<f64>,stamp:Value,revoked:bool,owner:Box<dyn FnMut()->bool>}
impl Gate{
 fn tick(&mut self)->bool{if let Some(now)=&self.now{self.clock=now();}if self.clock<0||self.seen.map(|n|self.clock<n).unwrap_or(false){self.issued=None;return false}self.seen=Some(self.clock);true}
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
  self.issued=None;if self.revoked||epoch!=self.epoch||revision!=self.revision||frame.len()!=32||!frame.iter().all(|x|*x==0.0||*x==1.0){return false}
  if !self.tick()||self.source().await.is_none(){return false}
  call(&self.pe,"POST","/api/sensors/energy.sensor",json!({"values":frame})).await;
  match self.source().await{Some(s) if s["active"]==true&&!s["lastUpdated"].is_null()&&nums(&s["lastValue"])==frame=>{self.accepted=frame;self.stamp=s["lastUpdated"].clone();self.issued=Some(self.clock);true},_=>false}
 }
 async fn consume(&mut self,epoch:&str,revision:&str,simulate:&mut dyn FnMut())->bool{
  if self.revoked||epoch!=self.epoch||revision!=self.revision{return false}if !(self.owner)(){self.revoke();return false}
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
 Gate{native,pe,re,machine,epoch:"epoch".into(),revision:"revision".into(),now:None,ttl,lease,clock:100,seen:None,issued:None,accepted:Vec::new(),stamp:Value::Null,revoked:false,owner:Box::new(move||{let n=owners.fetch_add(1,Ordering::SeqCst)+1;{if id=="real-owner-delay"&&n==2{std::thread::sleep(std::time::Duration::from_millis(1050));}id!="owner-denied"&&(id!="owner-lost-at-use"||n==1)}})}
}
