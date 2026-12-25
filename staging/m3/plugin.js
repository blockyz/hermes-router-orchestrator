import {host, PALETTE_AREA, TITLEBAR_AREAS} from '@hermes/plugin-sdk';
import {jsx} from 'react/jsx-runtime';
import {useState} from 'react';
function Proof(){
 const [label,set]=useState('M3 Run');
 const go=()=>label==='M3 Run' && invoke(set);
 return jsx('button',{onClick:go,children:label});
}
async function invoke(set){

   set('M3 Check');
   try{
    const s=await host.request('session.create',{profile:'m3proof',hidden:true});
    if(!s.session_id) throw Error('no session');
    const r=await host.request('command.dispatch',{session_id:s.session_id,name:'m3proof',profile:'m3proof',arg:crypto.randomUUID()});
    set(['plugin','exec'].includes(r.type) && /^M3 (OK|Error)/.test(r.output)?r.output:'M3 Error '+String(r.type));
   }catch(e){set('M3 Error '+String(e.message).slice(0,90))}
 }
export default {id:'m3proof',name:'M3 Proof',register(ctx){host.notify({kind:'info',message:'M3 Ready'});ctx.register({id:'run',area:PALETTE_AREA,data:{id:'m3proof.run',label:'M3 Run',run:()=>invoke(message=>{host.notify({kind:'info',message}); if(message!=='M3 Check')ctx.register({id:'out',area:PALETTE_AREA,data:{id:'m3proof.out',label:message,run:()=>{}}})})}});ctx.register({id:'proof',area:TITLEBAR_AREAS.center,render:()=>jsx(Proof,{})})}};
