(function(){
  var SEL='[data-usd]';
  function pad(n){var p=n.toFixed(2).split('.');p[0]=p[0].replace(/\B(?=(\d{3})+(?!\d))/g,',');return p.join('.');}
  function fmt(v,code){var s=pad(v);return /^[A-Z]{3}$/.test(code)?'\u200E'+s+' '+code:s;}
  function apply(d){
    if(!d||!d.rate||!(d.currency||d.symbol))return;
    var nodes=document.querySelectorAll(SEL);
    for(var i=0;i<nodes.length;i++){
      var el=nodes[i],usd=parseFloat(el.getAttribute('data-usd'));
      if(!isFinite(usd))continue;
      var out=fmt(usd*d.rate,d.currency||d.symbol);
      for(var j=0;j<el.childNodes.length;j++){
        var t=el.childNodes[j];
        if(t.nodeType===3&&/\$\s?[0-9][0-9,.]*/.test(t.nodeValue)){
          t.nodeValue=t.nodeValue.replace(/\$\s?[0-9][0-9,.]*/,out);break;
        }
      }
    }
  }
  var day=new Date().toISOString().slice(0,10),KEY='fx-usd:'+day;
  try{var c=sessionStorage.getItem(KEY);if(c){apply(JSON.parse(c));return;}}catch(e){}
  try{
    fetch('https://nawar-account.nwarictpro.workers.dev/geo',{mode:'cors',credentials:'omit'})
      .then(function(r){return r.ok?r.json():null;})
      .then(function(d){if(!d)return;try{sessionStorage.setItem(KEY,JSON.stringify(d));}catch(e){}apply(d);})
      .catch(function(){});
  }catch(e){}
})();
