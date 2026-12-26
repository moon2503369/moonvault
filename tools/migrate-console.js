// In der ALTEN App: F12 > Konsole, alles einfuegen, Enter. Die Seite vorher NICHT neu laden.
(async()=>{
  const list=[],parts=[],fehlt=[];
  for(const n of S.nodes.values()){
    let b=null;
    if(n.type==='file'){
      try{b=await getBlob(n.id)}catch(e){}
      if(!b){fehlt.push(n.name);continue}
      parts.push(b);
    }
    list.push({...n,enc:false,len:b?b.size:0});
  }
  const head=new Blob([JSON.stringify(list)]);
  const a=document.createElement('a');
  a.href=URL.createObjectURL(new Blob([String(head.size).padStart(12,'0'),head,...parts]));
  a.download='moonvault-umzug.mvx';a.click();
  console.log('Exportiert:',list.length,'Nicht lesbar:',fehlt);
})();
