/** TEST_ONLY bounded mTLS projection worker. Readings never cross stdio. */
import tls from 'node:tls';
import {readFileSync,writeFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {projectBedesElectrical} from './project_bedes_electrical.mjs';
const c=JSON.parse(readFileSync(process.argv[2]));
const hash=b=>createHash('sha256').update(b).digest('hex');
const suites=c.profile.tls.cipherSuites,groups=[...c.profile.tls.keyExchangeGroups.preferred,...c.profile.tls.keyExchangeGroups.fallback];
const server=tls.createServer({minVersion:'TLSv1.3',maxVersion:'TLSv1.3',cert:readFileSync(c.server.cert),key:readFileSync(c.server.key),ca:readFileSync(c.server.ca),...(c.server.crl?{crl:readFileSync(c.server.crl)}:{}),requestCert:true,rejectUnauthorized:true,ciphers:suites.join(':'),ecdhCurve:groups.join(':')},socket=>{
 socket.on('error',()=>{});
 socket.setTimeout(4000,()=>socket.destroy());
 if(!socket.authorized||socket.getProtocol()!=='TLSv1.3'||!suites.includes(socket.getCipher().standardName)||hash(socket.getPeerCertificate().raw)!==c.clientPin){socket.destroy();return;}
 let bytes=Buffer.alloc(0),done=false;
 socket.on('data',chunk=>{
  if(done)return;
  if(bytes.length+chunk.length>65540){socket.destroy();return;}
  bytes=Buffer.concat([bytes,chunk]);if(bytes.length<4)return;
  const n=bytes.readUInt32BE(0);if(n<2||n>65536){socket.destroy();return;}if(bytes.length<n+4)return;
  done=true;
  let result;
  try{if(bytes.length!==n+4)throw Error();result={ok:true,projection:projectBedesElectrical(JSON.parse(bytes.subarray(4).toString('utf8')))};}
  catch{result={ok:false,error:'PROJECTION_REFUSED'};}
  const body=Buffer.from(JSON.stringify(result));if(body.length>65536){socket.destroy();return;}
  const header=Buffer.alloc(4);header.writeUInt32BE(body.length);socket.end(Buffer.concat([header,body]));
 });
});
server.on('tlsClientError',()=>{});server.on('error',()=>process.exit(1));
server.maxConnections=4;
server.listen(0,'127.0.0.1',()=>writeFileSync(c.ready,JSON.stringify({port:server.address().port}),{mode:0o600,flag:'wx'}));
process.on('SIGTERM',()=>server.close(()=>process.exit(0)));
