import fs from 'fs';
const d='/tmp/claude-0/-home-user-Nuvo-Studio/6eac33f8-4f28-5b7b-aa08-5cfb2af1b313/scratchpad/poa/';
const rugjs=fs.readFileSync(d+'src/rug.js','utf8');
const fn=new Function(rugjs+';return {rugStatic,seatMarkup,drinkMarkup}')();
const svg=fn.rugStatic(0)+'<g id="seatG">'+fn.seatMarkup('sofa',2)+'</g><g id="drinkG"></g>';
const cr=[
['door','PikiWiki Israel 72265 a wooden door of a building in northern jaffa','ישראל פרקר','(Israel Preker)','CC BY 2.5','https://commons.wikimedia.org/wiki/File:PikiWiki_Israel_72265_a_wooden_door_of_a_building_in_northern_jaffa.jpg'],
['stairs','121603 old jaffa-alleys PikiWiki Israel','שלמה רודד','','CC BY 2.5','https://commons.wikimedia.org/wiki/File:121603_old_jaffa-alleys_PikiWiki_Israel.jpg'],
['arch','121607 old jaffa-alleys PikiWiki Israel','שלמה רודד','','CC BY 2.5','https://commons.wikimedia.org/wiki/File:121607_old_jaffa-alleys_PikiWiki_Israel.jpg'],
['passage','121604 old jaffa-alleys PikiWiki Israel','שלמה רודד','','CC BY 2.5','https://commons.wikimedia.org/wiki/File:121604_old_jaffa-alleys_PikiWiki_Israel.jpg'],
['tunnel','111050 old jaffa - a charming spot PikiWiki Israel','ליזי שאנן','','CC BY 2.5','https://commons.wikimedia.org/wiki/File:111050_old_jaffa_-_a_charming_spot_PikiWiki_Israel.jpg'],
['door-bw','111055 old jaffa - a charming spot PikiWiki Israel','ליזי שאנן','','CC BY 2.5','https://commons.wikimedia.org/wiki/File:111055_old_jaffa_-_a_charming_spot_PikiWiki_Israel.jpg'],
['facade','141743 jaffa - michelangelo street PikiWiki Israel','שלמה רודד','','CC BY 2.5','https://commons.wikimedia.org/wiki/File:141743_jaffa_-_michelangelo_street_PikiWiki_Israel.jpg'],
['mural','MUHA in Flea market in Jaffa 02','<bdi dir="ltr">Nizzan Cohen</bdi>','(הקרדיט לצילום; ציור הקיר הוא יצירת הסטריט-ארטיסט MUHA)','CC BY 4.0','https://commons.wikimedia.org/wiki/File:MUHA_in_Flea_market_in_Jaffa_02.jpg'],
['sea','Port of Jaffa from the south','<bdi dir="ltr">Nizzan Cohen</bdi>','','CC BY 4.0','https://commons.wikimedia.org/wiki/File:Port_of_Jaffa_from_the_south.jpg']];
const lic={'CC BY 2.5':'https://creativecommons.org/licenses/by/2.5','CC BY 4.0':'https://creativecommons.org/licenses/by/4.0'};
const li=cr.map(([k,t,a,x,l,u])=>`<li><a href="${u}" rel="noopener"><bdi dir="ltr">${t}</bdi></a> מאת ${a}${x?' '+x:''}, <a href="${lic[l]}" rel="noopener"><bdi dir="ltr">${l}</bdi></a>${k==='facade'?', נחתך':''}</li>`).join('\n    ');
let h=fs.readFileSync(d+'src/template.html','utf8');
h=h.replace('<!--RUGSVG-->',svg).replace('<!--RUGJS-->',rugjs).replace('<!--CREDITS-->',li);
fs.writeFileSync(d+'site/index.html',h);
console.log('built',h.length);
