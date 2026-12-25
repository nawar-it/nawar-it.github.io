(function(){
  var SEL='[data-usd]';
  var AR_DIGITS='٠١٢٣٤٥٦٧٨٩';
  var AR_LABEL={USD:'دولار',EGP:'جنيه',EUR:'يورو',GBP:'جنيه إسترليني',SAR:'ريال',AED:'درهم',QAR:'ريال قطري',KWD:'دينار',JOD:'دينار أردني',OMR:'ريال عماني',BHD:'دينار بحريني','$':'دولار','€':'يورو','£':'جنيه إسترليني'};
  function isAr(){
    var l=(document.documentElement.getAttribute('lang')||'').toLowerCase();
    return l.indexOf('ar')===0||/^\/ar(\/|$)/.test(location.pathname);
  }
  function toAr(s){return s.replace(/[0-9]/g,function(d){return AR_DIGITS.charAt(+d);});}
  function pad(n){
    var r=Math.round(n*100)/100;
    var s=(Math.abs(r-Math.round(r))<1e-9)?String(Math.round(r)):r.toFixed(2);
    var p=s.split('.');p[0]=p[0].replace(/\B(?=(\d{3})+(?!\d))/g,',');return p.join('.');
  }
  function fmt(v,code){
    var s=pad(v);
    if(isAr()){
      var lbl=AR_LABEL[code]||code;
      return '\u200F'+toAr(s)+(lbl?' '+lbl:'');
    }
    return /^[A-Z]{3}$/.test(code)?'\u200E'+s+' '+code:s;
  }
  function apply(d){
    if(!d||!d.rate||!(d.currency||d.symbol))return;
    var nodes=document.querySelectorAll(SEL);
    for(var i=0;i<nodes.length;i++){
      var el=nodes[i],usd=parseFloat(el.getAttribute('data-usd'));
      if(!isFinite(usd))continue;
      // the page already shows this price in dollars and in pounds, from the stored rate.
      // Converting it again would print a second, different pound figure next to the first.
      if(el.querySelector('.site-price-egp,.site-price-egp-inline'))continue;
      if(el.parentNode&&el.parentNode.querySelector&&el.parentNode.querySelector('.site-price-egp,.site-price-egp-inline')&&el.parentNode.getAttribute('data-usd')===null)continue;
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
