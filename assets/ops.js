'use strict';
(() => {
  const key='cnbtv-browser-id';
  function visitor(){
    let value=localStorage.getItem(key);
    if(!value || !/^[a-f0-9]{32,64}$/.test(value)){
      value=Array.from(crypto.getRandomValues(new Uint8Array(24)),b=>b.toString(16).padStart(2,'0')).join('');
      localStorage.setItem(key,value);
    }
    return value;
  }
  document.querySelectorAll('form[data-endpoint]').forEach(form=>{
    form.addEventListener('submit',async event=>{
      event.preventDefault();
      const button=form.querySelector('button[type=submit]'),feedback=form.querySelector('.form-feedback');
      button.disabled=true;feedback.textContent='Enviando...';
      try{
        const data=Object.fromEntries(new FormData(form));
        const file=data.arquivo_local;
        delete data.arquivo_local;
        if(file instanceof File&&file.size){
          if(file.size>3000000)throw new Error('Arquivo acima de 3 MB.');
          data.arquivo=await new Promise((resolve,reject)=>{const reader=new FileReader();reader.onload=()=>resolve(reader.result);reader.onerror=reject;reader.readAsDataURL(file);});
        }
        if(form.dataset.endpoint==='/api/publico/acao'&&data.acao!=='inscricao')data.visitante=visitor();
        const r=await fetch(form.dataset.endpoint,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)});
        const result=await r.json();
        if(!r.ok)throw new Error(result.erro||'Não foi possível salvar');
        feedback.textContent=result.mensagem||'Salvo com sucesso.';
        if(data.acao==='inscricao'||data.acao==='comentario'){form.reset();}
        else if(data.acao==='categoria'&&result.id){location.href='/central?cid='+result.id;}
        else setTimeout(()=>location.reload(),600);
      }catch(error){feedback.textContent=error.message;}
      finally{button.disabled=false;}
    });
  });
  document.querySelectorAll('[data-print]').forEach(b=>b.addEventListener('click',()=>window.print()));
})();
