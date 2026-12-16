"""Shared look for the site and the board: grey, 60/30/10, thin borders, big numbers.

Palette (Japanese traditional greys, DIC values):
  Shironezumi  白鼠  #BDC0BA   rules and hairlines
  Ginnezumi    銀鼠  #91989F   decorative only (too light for text or control borders)
Everything else is a tint or shade of those two, chosen for contrast:
  60%  page   #EEEFED   (Shironezumi lightened)
  30%  paper  #F8F9F7 surfaces, ink #23262A and muted #5B6068 for text
  10%  accent #165E83   (indigo, 藍): links, key figures, focus, primary button
"""

CSS = """
:root{--bg:#EEEFED;--paper:#F8F9F7;--ink:#23262A;--mute:#5B6068;--rule:#BDC0BA;--ctl:#6F767E;--hover:#E4E6E3;
--accent:#165E83;--bad:#8C4A3F;--r:6px}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.6 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;
font-variant-numeric:tabular-nums}
a{color:var(--accent);text-underline-offset:3px}
a:focus-visible,button:focus-visible,input:focus-visible,summary:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
.wrap{max-width:960px;margin:0 auto;padding:0 24px}
.skip-link{position:absolute;left:-999px}.skip-link:focus{left:12px;top:8px;background:var(--paper);padding:8px 12px;border:1px solid var(--ctl);z-index:9}
header.site{border-bottom:1px solid var(--rule)}
nav{display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px 24px;padding:20px 0}
nav .brand{font-weight:650;font-size:17px;letter-spacing:-.2px;color:var(--ink);text-decoration:none}
nav .links a{margin-left:24px;color:var(--mute);text-decoration:none;font-size:14px;white-space:nowrap}
nav .links a:hover,nav .links a[aria-current]{color:var(--ink)}
nav .links a[aria-current]{border-bottom:1px solid var(--ink)}
main{display:block}
main.wide,.wrap.wide{max-width:1200px}td .sub{min-width:240px}
.eyebrow{font-size:12px;letter-spacing:.08em;text-transform:uppercase;color:var(--mute);margin:0 0 12px}
h1{font-size:clamp(34px,6.2vw,56px);line-height:1.04;font-weight:650;letter-spacing:-1.4px;margin:72px 0 20px;max-width:15em}
h2{font-size:24px;line-height:1.2;font-weight:650;letter-spacing:-.4px;margin:0 0 12px}
h3{font-size:16px;margin:0 0 6px}
p{margin:0 0 14px}
.lede{font-size:19px;line-height:1.5;color:var(--mute);max-width:36em;margin-bottom:28px}
section{padding:56px 0;border-top:1px solid var(--rule)}
.meta{font-size:13px;color:var(--mute)}
.btn,button.btn{display:inline-block;font:inherit;font-size:15px;font-weight:550;line-height:1;padding:13px 20px;margin:0 10px 10px 0;background:transparent;
color:var(--ink);border:1px solid var(--ink);border-radius:var(--r);text-decoration:none;cursor:pointer}
.btn:hover{background:var(--ink);color:var(--paper)}
.btn.primary{border-color:var(--accent);color:var(--accent)}.btn.primary:hover{background:var(--accent);color:var(--paper)}
.btn.off{border-color:var(--rule);color:var(--mute);pointer-events:none;background:transparent}
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:0;border:1px solid var(--rule);border-radius:var(--r);background:var(--paper);margin:8px 0 0}
.stat{padding:22px 22px 20px;border-right:1px solid var(--rule)}.stat:last-child{border-right:0}
.stat .n{display:block;font-size:40px;line-height:1;font-weight:650;letter-spacing:-1px}
.stat .l{display:block;margin-top:10px;font-size:12px;letter-spacing:.06em;text-transform:uppercase;color:var(--mute)}
.tablewrap{overflow-x:auto;border:1px solid var(--rule);border-radius:var(--r);background:var(--paper)}
table{border-collapse:collapse;width:100%;font-size:15px}
caption{text-align:left;padding:14px 18px;font-size:13px;color:var(--mute);border-bottom:1px solid var(--rule)}
th,td{padding:16px 18px;text-align:left;vertical-align:top;border-bottom:1px solid var(--rule)}
tr:last-child td{border-bottom:0}
th{font-size:12px;letter-spacing:.06em;text-transform:uppercase;font-weight:550;color:var(--mute);white-space:nowrap;background:var(--paper)}
th[aria-sort]{cursor:pointer}th[aria-sort]:hover{color:var(--ink)}
tbody tr:hover{background:var(--hover)}
td.num{text-align:right;white-space:nowrap}th.num{text-align:right}
.dom{font-size:17px;font-weight:650;letter-spacing:-.2px}
.sub{display:block;font-size:13px;color:var(--mute);font-weight:400;letter-spacing:0;max-width:34em;margin-top:2px}
.big{font-size:24px;font-weight:650;letter-spacing:-.5px;line-height:1.1}
.good{color:var(--accent)}.bad{color:var(--bad)}
tr.skip{opacity:.55}
.tag{display:inline-block;font-size:12px;padding:2px 9px;border:1px solid var(--rule);border-radius:99px;color:var(--mute);background:transparent;white-space:nowrap}
.tag.live{border-color:var(--accent);color:var(--accent)}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(250px,1fr));gap:20px}
.card{border:1px solid var(--rule);border-radius:var(--r);padding:26px;background:var(--paper)}
.card .price{font-size:40px;font-weight:650;letter-spacing:-1px;line-height:1.1;margin:6px 0 12px}.price small{font-size:15px;font-weight:400;color:var(--mute);letter-spacing:0}
.note{border:1px solid var(--rule);border-left:3px solid var(--ctl);background:var(--paper);padding:12px 16px;font-size:14px;color:var(--mute);margin:20px 0;border-radius:var(--r)}
code,pre{font:13.5px ui-monospace,SFMono-Regular,Menlo,monospace}
code{background:var(--hover);padding:1px 6px;border-radius:4px}
pre#agent-prompt{white-space:pre-wrap;overflow-wrap:anywhere}
pre{background:var(--paper);border:1px solid var(--rule);border-radius:var(--r);padding:18px;overflow:auto}
details{border-top:1px solid var(--rule);padding:16px 0}details:last-of-type{border-bottom:1px solid var(--rule)}
summary{cursor:pointer;font-weight:600;font-size:16px}details p{margin:10px 0 0;color:var(--mute);max-width:40em}
ul.plain{padding-left:20px;margin:0 0 14px}ul.plain li{margin:6px 0}
.bar{display:flex;gap:16px;align-items:center;flex-wrap:wrap;margin:0 0 16px;font-size:14px;color:var(--mute)}
input[type=text],input[type=search],input[type=number]{font:inherit;font-size:14px;padding:9px 12px;background:var(--paper);color:var(--ink);border:1px solid var(--ctl);border-radius:var(--r)}
footer{padding:40px 0 56px;border-top:1px solid var(--rule);color:var(--mute);font-size:13px}
footer nav,footer .flinks{display:flex;gap:6px 22px;flex-wrap:wrap;padding:0 0 16px}footer a{color:var(--mute)}
@media(max-width:600px){.wrap{padding:0 18px}h1{margin-top:44px}section{padding:40px 0}.stat{border-right:0;border-bottom:1px solid var(--rule)}.stat:last-child{border-bottom:0}
nav .links a{margin:0 18px 0 0}th,td{padding:14px 14px}}
@media(prefers-reduced-motion:no-preference){.btn{transition:background .12s,color .12s}}
"""
