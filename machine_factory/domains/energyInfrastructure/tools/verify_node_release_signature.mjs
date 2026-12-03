#!/usr/bin/env node
/** Isolated, pinned OpenPGP check; no global key import or admission authority. */
import {readFileSync,readdirSync,lstatSync} from 'node:fs';
import {resolve,join} from 'node:path';
import {pathToFileURL} from 'node:url';
import {createHash} from 'node:crypto';
const sha=b=>createHash('sha256').update(b).digest('hex');
const require=(ok,message)=>{if(!ok)throw Error(message);};
const fingerprint='5be8a3f6c8a5c01d106c0ad820b1a390b168d356';
const packages={openpgp:{version:'6.3.3',tree:'c0e91d2ef4eff59049fb240bbf2819fe6a9b99c968d21b408a5f60942c26d4f2'},'eckey-utils':{version:'0.7.14',tree:'af9b188932cc292e87178610dbea8d474f13d3c2a5d184fd46f2b6199b05d65f'}};
function tree(directory){
 const files={};
 function walk(dir){for(const name of readdirSync(dir).sort()){
  const file=join(dir,name),info=lstatSync(file);require(!info.isSymbolicLink(),'Verifier symlink refused');
  if(info.isDirectory())walk(file);else {require(info.isFile()&&info.size<=16777216,'Unexpected verifier member');files[file.slice(directory.length+1)]=sha(readFileSync(file));}
 }}
 walk(directory);return Object.fromEntries(Object.entries(files).sort(([a],[b])=>a<b?-1:a>b?1:0));
}
async function main(){
 const args=process.argv.slice(2);require(args.length===5,'Usage: verifier.mjs <isolated-dir> <public-key.asc> <SHASUMS256.txt> <signature.sig> <node-archive.tar.xz>');
 const [directory,keyPath,checksumsPath,signaturePath,archivePath]=args.map(x=>resolve(x));
 const before={};
 for(const [name,pin] of Object.entries(packages)){
  const root=join(directory,'node_modules',name),inventory=tree(root);
  require(JSON.parse(readFileSync(join(root,'package.json'))).version===pin.version,'Verifier package version differs');
  require(sha(JSON.stringify(inventory))===pin.tree,'Verifier installed bytes differ from reviewed archive');before[name]=pin.tree;
 }
 const openpgp=await import(pathToFileURL(join(directory,'node_modules/openpgp/dist/node/openpgp.mjs')).href);
 const keyBytes=readFileSync(keyPath),checksumBytes=readFileSync(checksumsPath),signatureBytes=readFileSync(signaturePath);
 require(keyBytes.length<65536&&checksumBytes.length<65536&&signatureBytes.length<65536,'Release metadata size bound exceeded');
 const keys=await openpgp.readKeys({armoredKeys:keyBytes.toString('utf8')});
 require(keys.length===1&&keys[0].getFingerprint()===fingerprint,'Release key fingerprint differs from explicit project pin');
 const key=keys[0];
 async function verify(data,sig,verificationKey=key){
  const response=await openpgp.verify({message:await openpgp.createMessage({binary:new Uint8Array(data)}),signature:await openpgp.readSignature({binarySignature:new Uint8Array(sig)}),verificationKeys:verificationKey});
  require(response.signatures.length===1,'Exactly one release signature required');
  await response.signatures[0].verified;
  const parsedSignature=await response.signatures[0].signature;
  return {keyId:response.signatures[0].keyID.toHex(),created:parsedSignature.packets[0].created.toISOString()};
 }
 const signature=await verify(checksumBytes,signatureBytes);
 const changedChecksum=Buffer.from(checksumBytes);changedChecksum[0]^=1;
 const changedSignature=Buffer.from(signatureBytes);changedSignature[changedSignature.length-1]^=1;
 const rejects=async (data,sig)=>{try{await verify(data,sig);return false;}catch{return true;}};
 const checksumMutationRefused=await rejects(changedChecksum,signatureBytes),signatureMutationRefused=await rejects(checksumBytes,changedSignature);
 require(checksumMutationRefused&&signatureMutationRefused,'Mutated release metadata was not refused');
 const filename='node-v26.13.1-darwin-arm64.tar.xz';
 const matches=checksumBytes.toString('utf8').split('\n').filter(line=>line.endsWith('  '+filename));
 require(matches.length===1&&/^[0-9a-f]{64}  node-v26\.13\.1-darwin-arm64\.tar\.xz$/.test(matches[0]),'Exact unique archive checksum required');
 require(lstatSync(archivePath).isFile()&&lstatSync(archivePath).size<=67108864,'Archive bound exceeded');
 const archiveSHA256=sha(readFileSync(archivePath));require(archiveSHA256===matches[0].slice(0,64),'Archive differs from signed checksum');
 for(const [name,pin] of Object.entries(packages))require(sha(JSON.stringify(tree(join(directory,'node_modules',name))))===pin.tree,'Verifier bytes changed during execution');
 return {kind:'EI05_PINNED_NODE_RELEASE_OPENPGP_VERIFICATION',result:'PASS',at:new Date().toISOString(),
  verifierPackages:Object.fromEntries(Object.entries(packages).map(([name,value])=>[name,{version:value.version,installedTreeSHA256:value.tree}])),
  verifierSourceSHA256:sha(readFileSync(new URL(import.meta.url))),release:'v26.13.1',archiveFilename:filename,archiveSHA256,
  checksumSHA256:sha(checksumBytes),signatureSHA256:sha(signatureBytes),publicKeySHA256:sha(keyBytes),
  signerFingerprint:fingerprint.toUpperCase(),signature,checksumMutationRefused,signatureMutationRefused,
  releaseSignatureCryptographicallyVerified:true,archiveMatchesSignedChecksum:true,verifierFilesUnchanged:true,
  keySource:{repository:'nodejs/release-keys',commit:'481637f813e912c4aa3622d7964ab426c97b8e8d',path:'keys/'+fingerprint.toUpperCase()+'.asc'},
  runtime:{node:process.versions.node,openssl:process.versions.openssl},globalKeyImportPerformed:false,globalConfigChanged:false,
  ownerSignerAllowlistApproval:false,independentRuntimeQualification:false,completeSupplierSBOM:false,vulnerabilityClearance:false,
  fullAcceptanceCasesRun:0,domainAdmission:false,controlAction:'DENY'};
}
try{console.log(JSON.stringify(await main(),null,2));}catch(error){console.error(error.message);process.exitCode=1;}
