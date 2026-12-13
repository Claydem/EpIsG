// Minimal exclusive Web Locks implementation for deterministic multi-tab storage tests.
// A callback holds its lock until the returned promise settles, just like navigator.locks.
export class TestLocks {
  held=new Set();
  request(name,options,callback) {
    if(options.mode!=='exclusive'||!options.ifAvailable)throw Error('Unexpected lock request');
    if(this.held.has(name))return Promise.resolve().then(()=>callback(null));
    this.held.add(name);
    return Promise.resolve().then(()=>callback({name,mode:'exclusive'})).finally(()=>this.held.delete(name));
  }
}
export function installLocks(locks=new TestLocks()) {
  const descriptor=Object.getOwnPropertyDescriptor(globalThis,'navigator');
  const windowDescriptor=Object.getOwnPropertyDescriptor(globalThis,'window');
  Object.defineProperty(globalThis,'navigator',{value:{locks},configurable:true});
  Object.defineProperty(globalThis,'window',{value:{},configurable:true});
  return ()=>{
    if(descriptor)Object.defineProperty(globalThis,'navigator',descriptor);else delete globalThis.navigator;
    if(windowDescriptor)Object.defineProperty(globalThis,'window',windowDescriptor);else delete globalThis.window;
  };
}
