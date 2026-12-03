var THEMES=[
 {name:'ארוחת בוקר',field:'#f2b134',band:'#0d5654',motif:'#c8283a',plate:'#f8f3f1',food:'#f2b134'},
 {name:'כופתאות דלעת בקארי',field:'#e8742a',band:'#7a1f2b',motif:'#f6d28b',plate:'#f8f3f1',food:'#e8742a'},
 {name:'מוסקה קינואה ופטה',field:'#2f7da3',band:'#f4b6c2',motif:'#f2b134',plate:'#f8f3f1',food:'#8a2c37'},
 {name:'קנאפה',field:'#ef8aa0',band:'#0d5654',motif:'#f8f3f1',plate:'#f8f3f1',food:'#e8742a'}
];
function seatMarkup(seat,n){
 var s='';
 if(seat==='sofa'){
  var w=n*72+56,x=320-w/2;
  s+='<g class="seat"><rect x="'+x+'" y="300" width="'+w+'" height="84" fill="#7a1f2b"/>';
  s+='<rect x="'+x+'" y="354" width="'+w+'" height="30" fill="#5a1520"/>';
  for(var i=0;i<n;i++){s+='<rect x="'+(x+28+i*72+3)+'" y="306" width="66" height="50" fill="#c8283a"/>';}
  s+='</g>';
 }else{
  for(var j=0;j<n;j++){
   var a=90+j*360/n, r=a*Math.PI/180, cx=320+Math.cos(r)*104, cy=200+Math.sin(r)*104;
   s+='<g class="seat" style="animation-delay:'+(j*60)+'ms"><g transform="translate('+cx.toFixed(1)+' '+cy.toFixed(1)+') rotate('+(a-90)+')">';
   s+='<rect x="-24" y="22" width="48" height="10" fill="#5a1520"/><circle r="24" fill="#0d5654"/><circle r="12" fill="#f8f3f1"/></g></g>';
  }
 }
 return s;
}
function drinkMarkup(d){return d?'<g class="seat"><circle cx="356" cy="166" r="11" fill="#bfe3c4"/><rect x="354" y="152" width="4" height="30" fill="#f8f3f1"/><rect x="341" y="164" width="30" height="4" fill="#f8f3f1"/></g>':'';}
function rugStatic(t){
 var m=THEMES[t],s='';
 s+='<rect id="rb" x="20" y="20" width="600" height="400" fill="'+m.band+'"/>';
 for(var i=0;i<12;i++){s+='<rect x="4" y="'+(32+i*31)+'" width="16" height="18" fill="#2b1519"/><rect x="620" y="'+(32+i*31)+'" width="16" height="18" fill="#2b1519"/>';}
 s+='<rect id="rf" x="48" y="48" width="544" height="344" fill="'+m.field+'"/>';
 s+='<polygon id="rm" points="320,64 470,210 320,356 170,210" fill="'+m.motif+'"/>';
 s+='<polygon class="rm2" points="320,96 430,210 320,324 210,210" fill="'+m.field+'"/>';
 [[84,84],[556,84],[84,356],[556,356]].forEach(function(p){s+='<polygon class="rm3" points="'+p[0]+','+(p[1]-26)+' '+(p[0]+26)+','+p[1]+' '+p[0]+','+(p[1]+26)+' '+(p[0]-26)+','+p[1]+'" fill="'+m.motif+'"/>';});
 s+='<circle cx="320" cy="200" r="58" fill="#6b3f26"/><circle cx="320" cy="200" r="40" fill="'+m.plate+'"/>';
 s+='<circle id="rfood" cx="320" cy="200" r="24" fill="'+m.food+'"/><circle cx="308" cy="192" r="6" fill="'+m.plate+'"/><circle cx="332" cy="208" r="6" fill="'+m.plate+'"/>';
 return s;
}
