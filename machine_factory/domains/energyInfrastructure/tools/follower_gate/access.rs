// TEST_ONLY access shim appended in a private build; no native algorithms replaced.
pub fn energy_test_router(pe: std::sync::Arc<tokio::sync::RwLock<PerceptionEngine>>) -> axum::Router {router(pe)}
impl PerceptionEngine {
 pub async fn energy_test_osre(pe:&std::sync::Arc<tokio::sync::RwLock<Self>>,vector:Vec<f64>,mutate:bool){
  let mut state=pe.write().await;assert_eq!(vector.len(),state.dimension);state.persistent_vector=vector;
  if mutate {state.osre_fold.insert(98001,("test-only".to_string(),"or".to_string()));}
 }
}
