"""Landing hero of the office page: one sentence, motion, and the three doors of Brévane OS."""

from __future__ import annotations

import random


def _squares(n: int = 14, seed: int = 7) -> str:
    rnd = random.Random(seed)
    colors = ["#8ED1F2", "#8ED1F2", "#F4B400", "#34D399", "#E0383E"]
    out = []
    for i in range(n):
        x, y = rnd.randint(22, 33) * 40, rnd.randint(0, 9) * 40
        out.append(f'<i style="left:{x}px;top:{y}px;background:{rnd.choice(colors)};'
                   f'animation-delay:{rnd.uniform(0, 6):.2f}s;animation-duration:{rnd.uniform(4, 8):.2f}s"></i>')
    return "".join(out)


def html(to_bill_eur: float, to_bill_n: int, fgas_n: int) -> str:
    words = "The van is the prompt.".split()
    title = "".join(f'<span class="{"hi" if i >= 3 else ""}" style="animation-delay:{0.15 + i * 0.12:.2f}s">{w}&nbsp;</span>'
                    for i, w in enumerate(words))
    return f"""
<style>
.hero{{position:relative;overflow:hidden;border-radius:18px;border:1px solid rgba(142,209,242,.18);margin:6px 0 18px;
  padding:44px 44px 34px;background:#070F19;
  background-image:linear-gradient(rgba(142,209,242,.06) 1px,transparent 1px),linear-gradient(90deg,rgba(142,209,242,.06) 1px,transparent 1px);
  background-size:40px 40px}}
.hero .sq i{{position:absolute;width:40px;height:40px;opacity:0;animation:blink 6s infinite ease-in-out}}
@keyframes blink{{0%,100%{{opacity:0}}15%,45%{{opacity:.85}}60%{{opacity:0}}}}
@keyframes up{{from{{opacity:0;transform:translateY(26px)}}to{{opacity:1;transform:none}}}}
@keyframes drive{{from{{transform:translateX(-140px) scaleX(-1)}}to{{transform:translateX(1600px) scaleX(-1)}}}}
.hero .eyebrow{{position:relative;font-size:30px;font-weight:700;letter-spacing:-.03em;color:#E6F2FA;margin-bottom:14px;opacity:0;animation:up .6s forwards}}
.hero .eyebrow b{{color:#0070F3}} .hero .eyebrow span{{font-size:14px;font-weight:400;letter-spacing:.06em;color:#8FA9C2;margin-left:12px;text-transform:uppercase}}
.hero h1{{position:relative;font-size:clamp(40px,5.2vw,78px);line-height:1.02;font-weight:700;letter-spacing:-.02em;color:#E6F2FA;margin:0}}
.hero h1 span{{display:inline-block;opacity:0;color:#E6F2FA!important;animation:up .7s cubic-bezier(.2,.7,.2,1) forwards}}
.hero h1 span.hi{{color:#F4B400!important}}
.hero .lede{{position:relative;max-width:760px;font-size:19px;line-height:1.5;color:#B9CCDD;margin-top:18px;opacity:0;animation:up .8s .9s forwards}}
.hero .doors{{position:relative;z-index:2;display:flex;gap:14px;flex-wrap:wrap;margin-top:26px;opacity:0;animation:up .8s 1.2s forwards}}
.hero .door{{display:block;min-width:230px;padding:14px 18px;border-radius:14px;text-decoration:none!important;
  border:1px solid rgba(142,209,242,.35);background:rgba(18,48,77,.55);color:#E6F2FA!important;transition:transform .15s,border-color .15s}}
.hero .door:hover{{transform:translateY(-2px);border-color:#8ED1F2}}
.hero .door b{{display:block;font-size:17px}} .hero .door small{{color:#8FA9C2;font-size:13.5px}}
.hero .door.main{{background:#E6F2FA;color:#0B1F33!important;border-color:#E6F2FA}} .hero .door.main small{{color:#3B5A78}}
.hero .road{{position:absolute;left:0;right:0;bottom:12px;height:2px;background:repeating-linear-gradient(90deg,rgba(142,209,242,.25) 0 18px,transparent 18px 34px)}}
.hero .van{{position:absolute;bottom:14px;left:0;font-size:26px;animation:drive 14s linear infinite}}
.hero .kpis{{position:relative;display:flex;gap:28px;margin-top:22px;color:#8FA9C2;font-size:14px;opacity:0;animation:up .8s 1.5s forwards}}
@keyframes pulse{{0%,100%{{box-shadow:0 0 0 0 rgba(52,211,153,.7)}}70%{{box-shadow:0 0 0 10px rgba(52,211,153,0)}}}}
.hero .live{{display:inline-block;width:9px;height:9px;border-radius:50%;background:#34D399;margin-right:8px;animation:pulse 1.8s infinite}}
.hero .kpis b{{color:#E6F2FA;font-size:16px}}
</style>
<div class="hero"><div class="sq">{_squares()}</div>
 <div class="eyebrow">Setpoint<b>.</b> <span>for Brévane Froid &amp; Cuisine · every job back to setpoint</span></div>
 <h1>{title}</h1>
 <div class="lede">When a Brévane technician says “done”, agents draft the invoice from the contract, the warranty claim and the
 legal F-gas offer, each with its proof. The office approves in one click. Sage and EBP stay as they are.</div>
 <div class="doors">
  <a class="door main" href="#" target="_self"><b style="color:#0B1F33">Office · approve ↓</b><small>what the agents prepared</small></a>
  <a class="door" href="terrain" target="_blank"><b>Technician app ↗</b><small>open on a phone, dictate, tap Done</small></a>
  <a class="door" href="client" target="_blank"><b>Customer channel ↗</b><small>the customer answers YES</small></a>
 </div>
 <div class="kpis"><span><b>€{to_bill_eur:,.0f}</b> still to invoice ({to_bill_n} jobs)</span>
  <span><b>{fgas_n}</b> F-gas checks to offer on planned rounds</span><span><i class="live"></i>shadow mode · every figure from Brévane's data</span></div>
</div>"""
