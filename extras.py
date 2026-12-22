from app import app

JS = """<script>
(function(){
 var box=document.createElement('div'),t,n=0,busy=0;
 box.style.cssText='position:fixed;bottom:12px;left:12px;right:12px;z-index:99999;background:#1b2a4a;color:#fff;padding:14px;border-radius:12px;text-align:center;display:none;direction:rtl';
 document.body.appendChild(box);
 function show(m){box.textContent=m;box.style.display='block'}
 function start(){if(busy++)return;n=0;show('جاري المعالجة... 0 ثانية');t=setInterval(function(){show('جاري المعالجة... '+(++n)+' ثانية')},1000)}
 function end(code){if(--busy>0)return;clearInterval(t);if(code===0||code>=400)show('فشل الطلب، رقم الخطأ: '+code);else box.style.display='none'}
 var f=window.fetch;
 window.fetch=function(u,o){
  if(!o||String(o.method).toUpperCase()!=='POST')return f.apply(this,arguments);
  start();
  return f.apply(this,arguments).then(function(r){end(r.status);return r},function(e){end(0);throw e});
 };
 var op=XMLHttpRequest.prototype.open,se=XMLHttpRequest.prototype.send;
 XMLHttpRequest.prototype.open=function(m){this._p=String(m).toUpperCase()==='POST';return op.apply(this,arguments)};
 XMLHttpRequest.prototype.send=function(){var x=this;if(x._p){start();x.addEventListener('loadend',function(){end(x.status)})}return se.apply(x,arguments)};
 document.addEventListener('submit',function(e){setTimeout(function(){if(!e.defaultPrevented&&e.target.enctype==='multipart/form-data')start()},0)});
})();
</script>
<p style="text-align:center;font-size:12px;color:#777;direction:rtl">ملاحظات الأسعار والتوصيات تقديرية من الذكاء الاصطناعي، راجعها قبل الاعتماد عليها.</p>"""

@app.after_request
def add_extras(r):
    if r.mimetype == "text/html":
        r.direct_passthrough = False
        h = r.get_data(as_text=True)
        if "</body>" in h:
            r.set_data(h.replace("</body>", JS + "</body>"))
    return r
