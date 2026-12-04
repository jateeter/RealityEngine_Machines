include!("energy_gate/gate.rs");
#[tokio::main]async fn main(){
 let a:Vec<String>=std::env::args().collect();assert_eq!(a.len(),4);let machine:Value=serde_json::from_str(&std::fs::read_to_string(&a[1]).unwrap()).unwrap();let fixtures:Value=serde_json::from_str(&std::fs::read_to_string(&a[2]).unwrap()).unwrap();let mut rows=Vec::new();
 for c in fixtures["cases"].as_array().unwrap(){
  let id=c.get("scenario").and_then(|s|s.as_str()).unwrap_or(c["id"].as_str().unwrap());let mut frame=nums(&c["input"]);let held=nums(&c["held"]);assert_eq!(frame.len(),32);assert_eq!(held.len(),32);
  let native=Arc::new(RwLock::new(PerceptionEngine::new(98032)));let pe=energy_test_router(native.clone());let re=app(Engine::new(98032));call(&re,"POST","/api/machines",machine.clone()).await;
  let ttl=if id=="source-ttl-expired"{50}else{30000};let real_clock=id.starts_with("real-");let lease=if real_clock{1000}else if id=="source-ttl-expired"{20}else{100};call(&pe,"POST","/api/sources",source("energy.source","energy.sensor",ttl)).await;
  let mut callbacks=0;let mut callback=||{callbacks+=1;};let owners=Arc::new(AtomicUsize::new(0));let make=||make_gate(native.clone(),pe.clone(),re.clone(),machine["machine"]["id"].as_str().unwrap().to_string(),ttl,lease,id.to_string(),owners.clone());let mut g=make();if real_clock{let start=std::time::Instant::now();g.now=Some(Box::new(move||start.elapsed().as_millis() as i64));}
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
  if id=="real-expired"||id=="real-fresh-recovery"{tokio::time::sleep(std::time::Duration::from_millis(1050)).await;}
  let first=g.consume("epoch","revision",&mut callback).await;let mut second=false;
  if id=="repeat-live"{second=g.consume("epoch","revision",&mut callback).await;}if id=="fresh-after-expiry"{g.clock=201;g.ingest("epoch","revision",frame.clone()).await;second=g.consume("epoch","revision",&mut callback).await;}
  if id=="real-fresh-recovery"{g.ingest("epoch","revision",frame.clone()).await;second=g.consume("epoch","revision",&mut callback).await;}
  let expected_callbacks=first as i32+second as i32+if id=="zero-after-eligible"{1}else{0};assert_eq!(callbacks,expected_callbacks);
  let mut output=vec![ingested as i32,first as i32,second as i32];output.resize(16,0);rows.push(json!({"id":c["id"],"output":output}));
 }std::fs::write(&a[3],json!({"follower":"rust","cases":rows}).to_string()).unwrap();
}
