// In-process router only; no listener, peer, lease or operating authority.
use axum::{body::{Body,to_bytes},http::Request,Router};
use reality_engine::{Engine,app};
use serde_json::{Value,json};
use tower::ServiceExt;
async fn call(router:&Router,path:&str,body:Value)->Value {
 let response=router.clone().oneshot(Request::builder().method("POST").uri(path)
  .header("content-type","application/json").body(Body::from(body.to_string())).unwrap()).await.unwrap();
 assert!(response.status().is_success(),"probe route failed: {}",response.status());
 serde_json::from_slice(&to_bytes(response.into_body(),16777216).await.unwrap()).unwrap()
}
#[tokio::main]
async fn main(){
 let a:Vec<String>=std::env::args().collect();assert_eq!(a.len(),4);
 let machine:Value=serde_json::from_str(&std::fs::read_to_string(&a[1]).unwrap()).unwrap();
 let cases:Value=serde_json::from_str(&std::fs::read_to_string(&a[2]).unwrap()).unwrap();
 let mut results=Vec::new();
 for case in cases["cases"].as_array().unwrap(){
  let router=app(Engine::new(98032));call(&router,"/api/machines",machine.clone()).await;
  let mut frame=vec![0.0;98032];
  for (i,v) in case["input"].as_array().unwrap().iter().enumerate(){frame[97984+i]=v.as_f64().unwrap();}
  for (i,v) in case["seedOutput"].as_array().unwrap().iter().enumerate(){frame[98016+i]=v.as_f64().unwrap();}
  let response=call(&router,"/api/perceive",json!({"vector":frame,"includePerceptualSpace":true})).await;
  let space=response["perceptualSpace"].as_array().expect("dense native step result");assert_eq!(space.len(),98032);
  results.push(json!({"id":case["id"],"output":space[98016..98032].to_vec()}));
 }
 std::fs::write(&a[3],json!({"follower":"rust","cases":results}).to_string()).unwrap();
}
