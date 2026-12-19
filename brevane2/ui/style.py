"""Shared look of the three surfaces (office, field app, customer channel): sober dark SaaS."""

import streamlit as st

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@500;600&display=swap');
.stApp {background: #0B0F17;}
[data-testid="stHeaderActionElements"], h1 a, h2 a, h3 a, h4 a, h5 a {display:none !important;}
header[data-testid="stHeader"] {background: transparent;}
.block-container {padding-top: 1.1rem; max-width: 1320px;}
h1, h2, h3, h4 {font-family: Inter, system-ui, sans-serif !important; letter-spacing: -.01em; font-weight: 650 !important;}
/* top bar */
.bar {display:flex; align-items:center; gap:18px; padding: 4px 2px 12px 2px; border-bottom: 1px solid #1F2937; margin-bottom: 12px;}
.logo {display:flex; align-items:center; gap:12px;}
.logo .mk {width:38px; height:38px; border-radius:10px; display:grid; place-items:center; font: 700 15px Inter; color:#0B0F17; background:#E5E7EB;}
.logo .t {font: 650 18px/1.1 Inter, sans-serif; color:#E5E7EB;}
.logo .s {font-size:12.5px; color:#94A3B8; margin-top:3px;}
.chips {margin-left:auto; display:flex; gap:6px; flex-wrap:wrap; justify-content:flex-end;}
.chip {font: 500 11.5px Inter; color:#94A3B8; border:1px solid #1F2937; background:#111723; padding:6px 10px; border-radius:8px; white-space:nowrap;}
.chip b {font-family:Inter, system-ui, sans-serif; color:#E5E7EB; font-weight:600;}
.chip.live {border-color:#065F46; background:#052E22; color:#A7F3D0;} .chip.live b {color:#34D399;}
/* context banner */
.ctx {display:grid; grid-template-columns: 1fr 1fr 1.05fr; gap:10px; margin: 2px 0 14px;}
.ctx .p {background:#111723; border:1px solid #1F2937; border-radius:12px; padding:12px 14px; position:relative; overflow:hidden;}
.ctx .p::before {content:""; position:absolute; left:0; top:0; bottom:0; width:3px; background:var(--c);}
.ctx .h {font: 600 11px Inter; letter-spacing:.08em; text-transform:uppercase; color:#94A3B8;}
.ctx .tt {font: 600 14px Inter; color:#E5E7EB; margin:4px 0 6px;}
.ctx .m {display:flex; gap:14px; flex-wrap:wrap; font-size:12px; color:#94A3B8;}
.ctx .m b {font: 600 15px Inter, system-ui, sans-serif; color:#E5E7EB; display:block;}
/* cards */
.kpi {background:#111723; border-radius:12px; padding:14px 16px; border:1px solid #1F2937; height:100%;}
.kpi .lab {font-size:.7rem; color:#94A3B8; text-transform:uppercase; letter-spacing:.08em; font-weight:600;}
.kpi .val {font: 600 1.7rem/1.15 Inter, system-ui, sans-serif; color:#E5E7EB; margin:8px 0 4px; letter-spacing:-.02em;}
.kpi .sub {font-size:.82rem; color:#94A3B8;}
.kpi.red .val {color:#F87171;} .kpi.ice .val {color:#60A5FA;} .kpi.ok .val {color:#34D399;}
.hero {font-size:1rem; line-height:1.55; background:#111723; border:1px solid #1F2937; border-left:3px solid #F87171;
  padding:12px 16px; border-radius:12px; margin:2px 0 14px 0; color:#CBD5E1;}
.hero b {color:#F8FAFC;}
.hero.ice {border-left-color:#60A5FA;}
.step {background:#111723; border:1px solid #1F2937; border-radius:12px; padding:14px; height:100%; color:#CBD5E1; font-size:.92rem;}
.step b {color:#E5E7EB;}
.wf {background:#111723; border:1px solid #1F2937; border-radius:12px; padding:16px; height:100%;}
.wf .t {font-size:.78rem; color:#94A3B8;} .wf .a {margin:8px 0; font-weight:600; color:#E5E7EB;}
.wf .g {font: 600 1.35rem Inter, system-ui, sans-serif; color:#34D399; margin-top:6px;} .wf .h {font-size:.78rem; color:#60A5FA;}
.big {background:#0F1F1A; border:1px solid #065F46; color:#E5E7EB; border-radius:12px; padding:14px 18px; margin:8px 0;}
.big .n {font: 600 2rem Inter, system-ui, sans-serif; color:#34D399;}
.receipt {background:#111723; border-radius:10px; padding:11px 14px; margin:8px 0; border:1px solid #1F2937; color:#CBD5E1;}
/* phone frames (van app + client channel) */
.st-key-phone, .st-key-wa {max-width:400px; margin:0 auto; background:#0E141F !important; border:9px solid #1E2633 !important;
  border-radius:40px !important; padding:26px 16px 20px !important; box-shadow: 0 24px 60px rgba(0,0,0,.45); position:relative;}
.st-key-phone::before, .st-key-wa::before {content:""; position:absolute; top:8px; left:50%; transform:translateX(-50%); width:90px; height:20px; border-radius:20px; background:#000;}
.st-key-phone button {min-height:50px; font-size:1.02rem !important; border-radius:14px !important;}
.st-key-phone button[kind="primary"] {min-height:62px; font-size:1.15rem !important; font-weight:700 !important;}
.st-key-wa {background:#0B141A !important;}
.wahead {display:flex; align-items:center; gap:10px; padding:4px 2px 12px; border-bottom:1px solid #1F2937; margin-bottom:10px;}
.wahead .av {width:36px; height:36px; border-radius:50%; display:grid; place-items:center; background:#1F2C34; font: 600 13px Inter; color:#CBD5E1;}
.wahead .n {font-weight:600; font-size:14px;} .wahead .s {font-size:11.5px; color:#8BA3B3;}
.msg {max-width:86%; padding:9px 12px 18px; border-radius:12px; margin:6px 0; font-size:13.5px; line-height:1.42; position:relative; animation: pop .3s ease;}
.msg .tm {position:absolute; right:10px; bottom:4px; font-size:10px; color:rgba(255,255,255,.55);}
.msg.out {background:#005C4B; margin-left:auto; border-top-right-radius:3px;}
.msg.in {background:#1F2C34; border-top-left-radius:3px;}
.msg.sys {background:#111723; border:1px dashed #334155; color:#94A3B8; max-width:100%; text-align:center; font-size:12px; padding:8px 10px;}
@keyframes pop {from {opacity:0; transform: translateY(4px);} to {opacity:1; transform:none;}}
.inbox {display:grid; grid-template-columns: 1fr auto; gap:12px; align-items:center; padding:11px 14px 11px 16px; border-radius:10px;
  background:#111723; border:1px solid #1F2937; position:relative;}
.inbox::before {content:""; position:absolute; left:0; top:9px; bottom:9px; width:3px; border-radius:3px; background:var(--c, #94A3B8);}
.inbox .ti {font-weight:600; font-size:14px; color:#E5E7EB;} .inbox .de {font-size:12px; color:#94A3B8; margin-top:2px;}
.inbox .pf {font: 500 10.5px 'JetBrains Mono', monospace; color:#64748B; margin-top:3px;}
.inbox .eu {font: 600 15px Inter, system-ui, sans-serif; color:var(--c, #E5E7EB); text-align:right;} .inbox .eu small {display:block; font: 500 10.5px Inter; color:#94A3B8;}
.done-screen {text-align:center; padding:24px 8px;}
.done-screen .ok {width:78px; height:78px; margin:0 auto 14px; border-radius:50%; display:grid; place-items:center; font-size:36px; color:#34D399;
  background:#052E22; border:2px solid #34D399; animation: pop .4s ease;}
.done-screen h3 {margin:0 0 4px;} .done-screen p {color:#94A3B8; font-size:14px;}
.slot-new {background:#0F1F1A !important; border:1px solid #065F46 !important;}
.tour {display:grid; grid-template-columns:70px 1fr; gap:8px 12px; font-size:13px;}
.tour .h {font: 600 12px 'JetBrains Mono', monospace; color:#94A3B8; padding-top:9px;}
.tour .c {background:#111723; border:1px solid #1F2937; border-radius:10px; padding:8px 12px;}
.tour .c b {color:#E5E7EB;} .tour .c span {color:#94A3B8;}
/* live journey */
.jr {display:grid; grid-template-columns: repeat(4, 1fr); gap:10px; margin-top:6px;}
.jr .s {background:#111723; border:1px solid #1F2937; border-radius:12px; padding:12px 14px; min-height:150px; animation: pop .35s ease;}
.jr .s .n {font: 600 11px Inter; letter-spacing:.08em; color:#94A3B8; text-transform:uppercase;}
.jr .s .t {font: 600 14px Inter; color:#E5E7EB; margin:4px 0 8px;}
.jr .s .r {font-size:12.5px; color:#CBD5E1; line-height:1.55;}
.jr .s .r code, .mono {font: 500 11px 'JetBrains Mono', monospace; color:#94A3B8; background:transparent;}
.jr .s.on {border-color:#34D399;}
.cmp {display:grid; grid-template-columns:1fr 1fr; gap:8px; margin-top:6px;}
.cmp div {border:1px solid #1F2937; border-radius:8px; padding:7px 9px; font-size:12px;}
.cmp .a {color:#F87171;} .cmp .b {color:#34D399;}
.arch {display:flex; gap:8px; align-items:stretch; flex-wrap:wrap;}
.arch .b {flex:1; min-width:150px; background:#111723; border:1px solid #1F2937; border-radius:10px; padding:10px 12px; font-size:12.5px; color:#CBD5E1;}
.arch .b b {display:block; color:#E5E7EB; font-size:13px; margin-bottom:3px;}
.arch .ar {align-self:center; color:#475569;}

/* mobile: the phone frame becomes the screen */
@media (max-width: 640px) {
  .st-key-phone, .st-key-wa {border:0 !important; border-radius:0 !important; box-shadow:none !important; padding:6px 2px !important; max-width:100%;}
  .st-key-phone::before, .st-key-wa::before {display:none;}
  .block-container {padding: 0.6rem 0.7rem 2rem !important;}
  .ctx {grid-template-columns: 1fr;}
}
.qr {background:#fff; border-radius:12px; padding:10px; display:inline-block;}
.qr svg {display:block; width:100%; max-width:150px; height:auto; margin:0 auto;}
.feedrow {display:grid; grid-template-columns: 62px 1fr auto; gap:10px; align-items:center; padding:8px 12px; border-bottom:1px solid #1F2937; font-size:13px; animation: pop .3s ease;}
.feedrow .tm {font: 500 11px 'JetBrains Mono', monospace; color:#64748B;}
.feedrow .src {font: 600 10.5px Inter; color:#94A3B8; text-transform:uppercase; letter-spacing:.06em;}
.feedrow .eu {font: 600 13px Inter, system-ui, sans-serif;}
.status {display:inline-block; font: 600 11px Inter; padding:2px 8px; border-radius:99px; border:1px solid #334155; color:#94A3B8;}
.status.ok {border-color:#065F46; color:#34D399; background:#052E22;}
.status.wait {border-color:#78350F; color:#FBBF24; background:#2A1A05;}
/* today hero */
.today {display:grid; grid-template-columns: 1fr 1.35fr 1fr; gap:12px; margin-bottom:18px;}
.today .tc {background:#111723; border:1px solid #1F2937; border-radius:14px; padding:16px 18px;}
.today .lab {font: 600 11px Inter; letter-spacing:.08em; text-transform:uppercase; color:#94A3B8;}
.today .hn {font: 650 40px/1.1 Inter, system-ui, sans-serif; letter-spacing:-.035em; margin:10px 0 6px;}
.today .sub {font-size:12.5px; color:#94A3B8; line-height:1.5;}
.bars {margin:12px 0 10px; display:flex; flex-direction:column; gap:10px;}
.br {display:grid; grid-template-columns: 118px 1fr 52px 92px; gap:10px; align-items:center; font-size:12.5px; color:#CBD5E1;}
.br .tr {height:10px; background:#1F2937; border-radius:99px; overflow:hidden;} .br .tr div {height:100%; border-radius:99px;}
.br b {font: 600 14px Inter, system-ui, sans-serif; color:#E5E7EB; text-align:right;} .br em {font-style:normal; color:#94A3B8; font-size:12px;}
@media (max-width: 900px) {.today {grid-template-columns:1fr;}}
/* badges */
.badge {display:inline-grid; place-items:center; width:30px; height:30px; border-radius:8px; font: 700 11px Inter; letter-spacing:.02em; flex-shrink:0;}
.badge.cash {background:#052E22; color:#34D399; border:1px solid #065F46;}
.badge.pipe {background:#2A1A05; color:#FBBF24; border:1px solid #78350F;}
.inbox.b {grid-template-columns: 30px 1fr auto;}
.grp {font: 600 11px Inter; letter-spacing:.08em; text-transform:uppercase; margin:14px 0 6px; padding-left:2px;}
.grp.ok {color:#34D399;} .grp.wait {color:#FBBF24;}
.empty {border:1px dashed #334155; border-radius:12px; padding:22px; text-align:center; color:#94A3B8; font-size:14px; line-height:1.6;}
.empty b {color:#E5E7EB;}
/* ROI table */
.roit {background:#111723; border:1px solid #1F2937; border-radius:14px; padding:4px 16px;}
.roi {display:grid; grid-template-columns: 22px 30px 1.6fr 1fr 150px 110px 120px 70px; gap:14px; align-items:center; padding:12px 0; border-bottom:1px solid #1F2937; font-size:13px;}
.roi:last-child {border-bottom:0;}
.roi .rk {font: 600 13px Inter, system-ui, sans-serif; color:#64748B;}
.roi b {color:#E5E7EB;} .roi .de {font-size:11.5px; color:#94A3B8; margin-top:2px;}
.roi .rbar {height:8px; background:#1F2937; border-radius:99px; overflow:hidden;} .roi .rbar div {height:100%; border-radius:99px;}
.roi .num {font: 600 15px Inter, system-ui, sans-serif; color:#E5E7EB; text-align:right;} .roi .num.sm {font-size:13px;}
.roi small, .roi .who small {display:block; font: 400 10.5px Inter; color:#64748B; margin-top:2px;}
.roi .num small {white-space:nowrap; overflow:hidden; text-overflow:ellipsis;}
.roi .who {color:#CBD5E1; font-size:12.5px;}
/* bridge */
.bridge {display:grid; grid-template-columns: repeat(4, 1fr); gap:12px; margin-bottom:12px;}
.bc {background:#111723; border:1px solid #1F2937; border-radius:14px; padding:16px;}
.bc .lab {font: 600 11px Inter; letter-spacing:.08em; text-transform:uppercase; color:#94A3B8;}
.bc .hn {font: 600 28px/1.1 Inter, system-ui, sans-serif; color:#E5E7EB; margin:10px 0;}
.bc .pair {display:flex; align-items:center; gap:6px; flex-wrap:wrap; margin-bottom:8px;}
.bc .pp, .bc .pl {font: 500 10.5px 'JetBrains Mono', monospace; padding:3px 7px; border-radius:6px;}
.bc .pp {background:#0F1B2E; color:#93C5FD; border:1px solid #1E3A5F;} .bc .pl {background:#2A1212; color:#FCA5A5; border:1px solid #5F1E1E;}
.bc .ar, .exline .ar {color:#64748B;}
.bc .sub {font-size:12px; color:#94A3B8; line-height:1.5;}
.exline {background:#111723; border:1px solid #1F2937; border-left:3px solid #34D399; border-radius:10px; padding:10px 14px; font-size:13px; color:#CBD5E1;}
.exline .lab {font: 600 10.5px Inter; letter-spacing:.08em; text-transform:uppercase; color:#34D399; margin-right:6px;}
.exline b {color:#E5E7EB;}
.acc {display:grid; grid-template-columns: 1.1fr 1.6fr 100px; gap:12px; align-items:center; padding:9px 0; border-bottom:1px solid #1F2937; font-size:13px;}
.acc b {color:#E5E7EB;} .acc small {display:block; color:#64748B; font-size:11px;}
.acc .stack {display:flex; height:10px; background:#1F2937; border-radius:99px; overflow:hidden;}
.acc .num {font: 600 13px Inter, system-ui, sans-serif; text-align:right; color:#E5E7EB;}
.leg2 {display:flex; gap:14px; font-size:11px; color:#94A3B8; padding:8px 0 4px;} .leg2 i {display:inline-block; width:9px; height:9px; border-radius:2px; margin-right:5px;}
@media (max-width: 900px) {.bridge {grid-template-columns: 1fr 1fr;} .roi {grid-template-columns: 22px 30px 1fr 110px;} .roi .rbar, .roi .who, .roi .num.sm {display:none;}}
/* one Brévane bridge */
.pont {display:grid; grid-template-columns: 220px 1fr 220px; gap:0; align-items:stretch; margin: 4px 0 14px;}
.pont .side {background:#111723; border:1px solid #1F2937; padding:18px; display:flex; flex-direction:column; gap:14px;}
.pont .paris {border-radius:14px 0 0 14px; border-top:3px solid #60A5FA;} .pont .lyon {border-radius:0 14px 14px 0; border-top:3px solid #F87171;}
.pont .sn {font: 650 16px Inter; color:#E5E7EB;} .pont .sys {font-size:12px; color:#94A3B8; margin-top:-8px;}
.pont .sb b {display:block; font: 650 26px/1.1 Inter; color:#E5E7EB; letter-spacing:-.02em;} .pont .sb small {font-size:12px; color:#94A3B8;}
.pont .core {background:linear-gradient(180deg, #0F1A16, #0E1420); border-top:1px solid #1F2937; border-bottom:1px solid #1F2937; padding:14px 22px;}
.pont .ct {display:flex; align-items:center; gap:8px; font: 650 13px Inter; color:#E5E7EB; margin-bottom:6px;}
.pont .ct .dot {width:8px; height:8px; border-radius:50%; background:#34D399;}
.pont .ct .ctr {margin-left:auto; font: 500 11.5px Inter; color:#64748B;}
.lk {display:grid; grid-template-columns: 96px 120px 1fr 160px 190px; gap:12px; align-items:center; padding:11px 0; border-bottom:1px solid #1F2937;}
.lk:last-child {border-bottom:0;}
.lk .lt {font: 600 12px Inter; color:#94A3B8; text-transform:uppercase; letter-spacing:.06em;}
.lk .pp, .lk .pl {font: 500 11.5px 'JetBrains Mono', ui-monospace, monospace; padding:4px 8px; border-radius:6px; white-space:nowrap;}
.lk .pp {justify-self:start; background:#0F1B2E; color:#93C5FD; border:1px solid #1E3A5F;} .lk .pl {justify-self:end; background:#2A1212; color:#FCA5A5; border:1px solid #5F1E1E;}
.lk .wire {height:2px; background:linear-gradient(90deg, #60A5FA, #34D399, #F87171); position:relative; opacity:.7;}
.lk .wire i {position:absolute; left:50%; top:50%; width:10px; height:10px; margin:-5px; border-radius:50%; background:#0B0F17; border:2px solid #34D399;}
.lk .lv b {font: 650 17px Inter; color:#E5E7EB;} .lk .lv small {display:block; font-size:11px; color:#64748B; margin-top:1px;}
.lk .mini {height:4px; border-radius:99px; background:#1F2937; margin-top:5px; overflow:hidden;} .lk .mini div {height:100%; background:#34D399;}
.ba {display:grid; grid-template-columns: 1fr 40px 1.25fr; gap:0; align-items:stretch; margin-bottom:18px;}
.ba .b1, .ba .b2 {background:#111723; border:1px solid #1F2937; border-radius:12px; padding:14px 16px;}
.ba .b1 {border-left:3px solid #F87171;} .ba .b2 {border-left:3px solid #34D399;}
.ba .arr {display:grid; place-items:center; color:#64748B; font-size:20px;}
.ba .lab {font: 600 10.5px Inter; letter-spacing:.08em; text-transform:uppercase; color:#94A3B8; margin-bottom:8px;}
.ba .hand {font: italic 500 18px Georgia, serif; color:#FCA5A5; margin-bottom:6px;}
.ba .eqn {font: 650 18px Inter; color:#E5E7EB; margin-bottom:6px;} .ba .eqn span {font: 500 13px Inter; color:#94A3B8; margin-left:6px;}
.ba .sub {font-size:12.5px; color:#94A3B8;}
@media (max-width: 1000px) {.pont {grid-template-columns:1fr;} .pont .paris, .pont .lyon {border-radius:14px;} .lk {grid-template-columns: 1fr auto;} .lk .wire, .lk .pp, .lk .pl {display:none;} .ba {grid-template-columns:1fr;} .ba .arr {display:none;}}
/* brand */
.logo .t .os {font: 700 10.5px Inter; letter-spacing:.08em; color:#0F172A; background:#E5E7EB; border-radius:5px; padding:2px 6px; vertical-align:3px; margin-left:4px;}
.brandbar {display:flex; align-items:center; justify-content:center; gap:8px; font: 500 14px Inter; color:#94A3B8; margin: 2px 0 10px;}
.brandbar b {color:#E5E7EB; font-weight:650;}
.wahead .av svg {display:block;}
.hn, .val, .num, .eu, .sb b, .br b, .lv b, .bc .hn, .roi .num, .acc .num {font-variant-numeric: tabular-nums !important;}
.warnbox {background:#2A1A05; border:1px solid #78350F; color:#FCD34D; border-radius:8px; padding:7px 10px; font-size:12px; margin:4px 0 6px;}
.guard {display:grid; grid-template-columns: repeat(4, 1fr); gap:10px; margin: 6px 0 14px;}
.guard div {background:#111723; border:1px solid #1F2937; border-radius:12px; padding:12px 14px; font-size:12.5px; color:#94A3B8;}
.guard b {display:block; color:#E5E7EB; font-size:13.5px; margin-bottom:4px;}
.badge.ops {background:#0F1B2E; color:#93C5FD; border:1px solid #1E3A5F;}
.chips2 {display:flex; gap:6px; flex-wrap:wrap; margin-top:6px;}
.pc {font: 500 11px 'JetBrains Mono', ui-monospace, monospace; padding:3px 8px; border-radius:6px; border:1px solid;}
.pc small {font: 500 10px Inter; margin-left:6px; opacity:.85;}
.pc.ok {color:#34D399; border-color:#065F46; background:#052E22;} .pc.shop {color:#FBBF24; border-color:#78350F; background:#2A1A05;}
.pc.no {color:#F87171; border-color:#5F1E1E; background:#2A1212;}
.pl {display:grid; grid-template-columns: 1.7fr 110px 80px 80px 1fr 130px; gap:14px; align-items:center; padding:12px 0; border-bottom:1px solid #1F2937; font-size:13px;}
.pl b {color:#E5E7EB;} .pl small {display:block; font: 400 11px Inter; color:#64748B; margin-top:2px;}
.pl .num {font: 650 15px Inter, sans-serif; color:#E5E7EB; text-align:right; font-variant-numeric: tabular-nums;} .pl .num.sm {font-size:13px; color:#CBD5E1;}
.pl .rbar {height:8px; background:#1F2937; border-radius:99px; overflow:hidden;} .pl .rbar div {height:100%; border-radius:99px;}
.pl.tot {border-bottom:0;} .pl.tot .num {font-size:18px; color:#34D399;}
@media (max-width: 900px) {.pl {grid-template-columns: 1fr 110px;} .pl .num.sm, .pl .rbar {display:none;}}
/* product chrome: hide the framework toolbar, keep it a product */
[data-testid="stToolbar"], [data-testid="stDecoration"], #MainMenu, footer {display:none !important;}
.tip {display:inline-block; color:#64748B; cursor:help; font-size:12px; margin-left:3px;}
.tip:hover {color:#E5E7EB;}
.inbox > div {min-width:0;}
.inbox .pf, .inbox .de {white-space:nowrap; overflow:hidden; text-overflow:ellipsis;}
.today .sub {font-size:13px;}
/* page header + workflow summary (home) */
.phead {margin: 6px 0 16px;} .phead h2 {font: 650 22px Inter, sans-serif !important; margin:0 !important; padding:0 !important; color:#F1F5F9;}
.phead p {margin:4px 0 0; color:#94A3B8; font-size:14px;}
.flow {display:flex; align-items:stretch; gap:6px; margin: 0 0 18px;}
.flow .fs {flex:1; background:#111723; border:1px solid #1F2937; border-radius:12px; padding:12px 14px; min-width:0;}
.flow .st {font: 600 10.5px Inter; letter-spacing:.08em; text-transform:uppercase; color:#64748B;}
.flow .fl {font-size:12.5px; color:#CBD5E1; margin-top:4px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;}
.flow .fv {font: 650 24px Inter, sans-serif; color:#F1F5F9; margin-top:6px; font-variant-numeric: tabular-nums;}
.flow .fsub {font-size:11.5px; color:#94A3B8; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;}
.flow .fa {align-self:center; color:#334155; font-size:20px;}
@media (max-width: 1000px) {.flow {flex-wrap:wrap;} .flow .fa {display:none;} .flow .fs {flex:1 1 30%;}}
.chip.demo {color:#FBBF24; border-color:#78350F; background:#2A1A05;}
.dayline {background:#111723; border:1px solid #1F2937; border-radius:10px; padding:10px 14px; font-size:13.5px; color:#94A3B8; margin-bottom:10px;}
.dayline span {font: 600 10.5px Inter; letter-spacing:.08em; text-transform:uppercase; color:#64748B; margin-right:10px;}
.dayline b {color:#E5E7EB; font-variant-numeric: tabular-nums;}
/* field app: jobs as cards, numbered steps, big mic */
.tstep {font: 600 11px Inter; letter-spacing:.08em; text-transform:uppercase; color:#64748B; margin: 14px 0 8px;}
.st-key-t_job, .st-key-t_job [data-testid="stRadio"], .st-key-t_job [data-testid="stRadio"] > div {width:100% !important;}
.st-key-t_job [role="radiogroup"] {gap:8px; width:100% !important; display:flex; flex-direction:column;}
.st-key-t_job [role="radiogroup"] > div {box-sizing:border-box; width:100% !important;}
.st-key-t_job [role="radiogroup"] > div {width:100%; border:1px solid #1F2937; background:#111723; border-radius:14px; padding:10px 12px 12px;}
.st-key-t_job [role="radiogroup"] > div[data-selected="true"], .st-key-t_job [role="radiogroup"] > div:has(input:checked) {border-color:#34D399; background:#0F1F1A;}
.st-key-t_job label[data-testid="stRadioOption"] {width:100%; margin:0;}
.st-key-t_job label[data-testid="stRadioOption"] p {font-size:15px !important;}
.tjob {background:#0B0F17; border:1px dashed #334155; border-radius:12px; padding:10px 12px; font-size:12.5px; color:#94A3B8;}
.tjob b {display:block; color:#E5E7EB; font-size:14px; margin-bottom:2px;}
.st-key-phone [data-testid="stAudioInput"] {border:1px solid #065F46; border-radius:14px; background:#0F1F1A; padding:6px;}
/* field app: compact on a phone, the main button always reachable */
@media (max-width: 640px) {
  .st-key-t_job [role="radiogroup"] > div {padding:8px 10px 9px;}
  .st-key-t_job label[data-testid="stRadioOption"] p {font-size:14px !important;}
  .tstep {margin: 8px 0 6px;}
  .tjob {padding:7px 10px;}
}
.st-key-t_done {position: sticky; bottom: 8px; z-index: 20;}
.st-key-t_done button {box-shadow: 0 8px 24px rgba(0,0,0,.5);}
.vleg {display:flex; gap:14px; font-size:12px; color:#94A3B8; margin: 8px 0 10px;}
.vleg span::before {content:""; display:inline-block; width:10px; height:10px; border-radius:3px; margin-right:6px; vertical-align:-1px;}
.vleg .ok::before {background:#34D399;} .vleg .ld::before {background:#FBBF24;} .vleg .or::before {background:transparent; border:1.5px dashed #F87171; box-sizing:border-box;}
.vhead {display:flex; flex-direction:column; margin-bottom:6px;} .vhead b {color:#E5E7EB; font-size:14.5px;}
.vhead span {color:#94A3B8; font-size:12px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;}
.vhead .vt {display:flex; justify-content:space-between; align-items:center;}
.vhead .vc {display:flex; gap:6px;} .vhead .vc i {font-style:normal; font:600 11.5px 'JetBrains Mono',monospace; padding:2px 8px; border-radius:99px; border:1px solid;}
.vhead .vc .ok {color:#34D399; border-color:#134E3A; background:#06231A;} .vhead .vc .ld {color:#FBBF24; border-color:#5C4310; background:#221805;}
.vhead .vc .or {color:#F87171; border-color:#5B1E1E; background:#220C0C;}
</style>"""


def inject() -> None:
    st.markdown(CSS, unsafe_allow_html=True)
