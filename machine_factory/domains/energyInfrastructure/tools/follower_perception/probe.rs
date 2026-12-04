// Native in-process PE router; no listener or operating authority.
use axum::{body::{Body,to_bytes},http::Request,Router};
use reality_engine::{Engine,app,pe::{PerceptionEngine,pe_app}};
use serde_json::{Value,json};use tower::ServiceExt;
async fn call(router:&Router,method:&str,path:&str,body:Value)->Value{
 let response=router.clone().oneshot(Request::builder().method(method).uri(path).header("content-type","application/json").body(Body::from(body.to_string())).unwrap()).await.unwrap();
 assert!(response.status().is_success(),"{} {}: {}",method,path,response.status());serde_json::from_slice(&to_bytes(response.into_body(),16777216).await.unwrap()).unwrap()
}
#[tokio::main]async fn main(){
 let a:Vec<String>=std::env::args().collect();assert_eq!(a.len(),4);let machine:Value=serde_json::from_str(&std::fs::read_to_string(&a[1]).unwrap()).unwrap();let fixtures:Value=serde_json::from_str(&std::fs::read_to_string(&a[2]).unwrap()).unwrap();let mut rows=Vec::new();
 for c in fixtures["cases"].as_array().unwrap(){
  let id=c["id"].as_str().unwrap();let input=c["input"].as_array().unwrap();assert_eq!(input.len(),32);let pe=pe_app(PerceptionEngine::new(98032));let ttl=if id=="ttl-expired"||id=="refreshed"{50}else{30000};
  let created=call(&pe,"POST","/api/sources",json!({"id":"energy.source","name":"energy.source","type":"sensor","sensorId":"energy.sensor","active":false,"region":{"offset":97984,"length":32},"ttlMs":ttl})).await;
  let source=created["source"]["id"].as_str().unwrap();let path=format!("/api/sources/{}",source);
  if id!="never-fed"{call(&pe,"POST","/api/sensors/energy.sensor",json!({"values":input})).await;}
  if id=="paused"{call(&pe,"PATCH",&path,json!({"active":false})).await;}if id=="removed"{call(&pe,"DELETE",&path,json!({})).await;}
  if id=="ttl-expired"||id=="refreshed"{tokio::time::sleep(std::time::Duration::from_millis(80)).await;}if id=="refreshed"{call(&pe,"POST","/api/sensors/energy.sensor",json!({"values":input})).await;}
  let state=call(&pe,"GET","/api/state",json!({})).await;let current=state["sources"].as_array().unwrap().iter().find(|s|s["id"].as_str()==Some(source));let assembled=state["assembledVector"].as_array().unwrap();assert_eq!(assembled.len(),98032);
  let same=assembled[97984..98016].iter().zip(input).all(|(a,b)|a.as_f64()==b.as_f64());let zero=assembled[97984..98016].iter().all(|v|v.as_f64()==Some(0.0));
  let mut bits:Vec<i32>=vec![current.is_some() as i32,current.map(|s|s["active"].as_bool().unwrap()).unwrap_or(false) as i32,same as i32,zero as i32];
  if c["bridgeClassifier"].as_bool()==Some(true){let re=app(Engine::new(98032));call(&re,"POST","/api/machines",machine.clone()).await;let response=call(&re,"POST","/api/perceive",json!({"vector":assembled,"includePerceptualSpace":true})).await;let space=response["perceptualSpace"].as_array().unwrap();assert_eq!(space.len(),98032);assert!(space[98019..98032].iter().all(|v|v.as_f64()==Some(0.0)));bits.extend(space[98016..98019].iter().map(|v|{let n=v.as_f64().unwrap();assert!(n==0.0||n==1.0);n as i32}));}
  bits.resize(16,0);rows.push(json!({"id":id,"output":bits}));
 }std::fs::write(&a[3],json!({"follower":"rust","cases":rows}).to_string()).unwrap();
}
