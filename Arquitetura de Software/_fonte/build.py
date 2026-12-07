"""Build self-contained lesson HTML files from body fragments.

Usage: python build.py <src_dir> <out_dir>
Each fragment src/NN-slug.html starts with: <!--title: Title | promise-->
"""
import re
import sys
from pathlib import Path

LESSONS = [
    ("01-o-que-e-arquitetura", "O que é arquitetura: decisões caras de reverter"),
    ("02-estilo-em-camadas", "Estilo em camadas"),
    ("03-pipes-and-filters", "Pipes and filters"),
    ("04-microkernel", "Microkernel: núcleo estável e plugins"),
    ("05-monolito-modular", "Monólito modular"),
    ("06-adr", "ADR: registrar a decisão e o porquê"),
    ("07-api-como-contrato", "API como contrato e o estilo REST"),
    ("08-tipos-de-api", "REST, gRPC, GraphQL ou WebSocket?"),
    ("09-evolucao-de-contrato", "Erros, idempotência e versionamento de API"),
    ("10-api-gateway", "API gateway"),
    ("11-microsservicos-e-fronteiras", "Microsserviços: onde cortar as fronteiras"),
    ("12-banco-por-servico", "Banco por serviço e persistência poliglota"),
    ("13-cap-e-consistencia-eventual", "Teorema CAP e consistência eventual"),
    ("14-saga", "SAGA: transação distribuída sem trava global"),
    ("15-event-sourcing", "Event sourcing"),
    ("16-cqrs", "CQRS: separar escrita de leitura"),
    ("17-estrangulador", "Padrão estrangulador: migrar o legado aos poucos"),
    ("18-governanca-e-observabilidade", "Governança: correlação, traces e chassi"),
    ("19-broker-e-mediator", "Eventos: broker ou mediator?"),
    ("20-fila-ou-log", "Fila ou log distribuído: RabbitMQ e Kafka"),
    ("21-consumidor-idempotente", "Consumidor idempotente, outbox e DLQ"),
    ("22-modelos-de-nuvem", "IaaS, PaaS, SaaS e responsabilidade compartilhada"),
    ("23-conteineres", "Contêineres"),
    ("24-kubernetes", "Kubernetes: réplicas, probes e rollback"),
]

COLORS = {
    "blue": "#3767A8", "amber": "#B87A12", "purple": "#5A4BD1",
    "green": "#2F8A5B", "teal": "#0E7C86", "sand": "#8A6A3F", "red": "#B83A31",
}

ICONS = {
    "play": '<polygon points="7,5 19,12 7,19"/>',
    "alert": '<path d="M12 3 22 20H2Z"/><line x1="12" y1="10" x2="12" y2="14"/><circle cx="12" cy="17" r=".6"/>',
    "search": '<circle cx="10.5" cy="10.5" r="6.5"/><line x1="15.5" y1="15.5" x2="21" y2="21"/>',
    "tag": '<path d="M3 3h8l10 10-8 8L3 11Z"/><circle cx="7.5" cy="7.5" r="1.2"/>',
    "wrench": '<path d="M14 7a4 4 0 0 0 5 5l-8 8a2 2 0 0 1-3-3l8-8a4 4 0 0 0-2-2Z"/>',
    "shield": '<path d="M12 3 20 6v6c0 5-4 8-8 9-4-1-8-4-8-9V6Z"/>',
    "book": '<path d="M4 4h7a2 2 0 0 1 2 2v14a2 2 0 0 0-2-2H4Z"/><path d="M20 4h-5a2 2 0 0 0-2 2v14a2 2 0 0 1 2-2h5Z"/>',
    "check": '<rect x="3" y="3" width="18" height="18" rx="2"/><polyline points="7,12 11,16 17,8"/>',
    "link": '<path d="M10 14a4 4 0 0 0 6 0l3-3a4 4 0 0 0-6-6l-1 1"/><path d="M14 10a4 4 0 0 0-6 0l-3 3a4 4 0 0 0 6 6l1-1"/>',
}

CSS = """
:root{color-scheme:light;--bg:#FFFFFF;--sub:#F5F7F9;--ink:#1B2632;--body:#263444;--muted:#4A5D72;--subtle:#677A8E;
--line:#E3E8ED;--line2:#CBD3DB;--sandbg:#FCFAF7;--sandbd:#E6D5C1;--sandtx:#5B4630;--term:#5A4BD1;--termbg:#ECEAFB;
--ok:#2F8A5B;--okbg:#E3F3EA;--bad:#B83A31;--badbg:#FBE6E3;--focus:#3767A8;--out:#3767A8;--back:#C9A96E;--err:#B83A31}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--body);font:16px/1.65 Onest,system-ui,-apple-system,"Segoe UI",sans-serif}
main{max-width:760px;margin:0 auto;padding:40px 16px 80px}
h1{font-weight:700;font-size:clamp(24px,3.4vw,30px);letter-spacing:-0.03em;line-height:1.2;color:var(--ink);margin:8px 0 6px;text-wrap:balance}
.promise{color:var(--muted);margin:0 0 22px;font-size:17px}
.series{font:600 12px Oxanium,system-ui,sans-serif;letter-spacing:.08em;text-transform:uppercase;color:var(--subtle)}
.series a{color:inherit}
h2{display:flex;align-items:center;gap:10px;font:600 12px Oxanium,system-ui,sans-serif;letter-spacing:.08em;text-transform:uppercase;margin:44px 0 12px;color:var(--c)}
h2 .ic{width:26px;height:26px;border-radius:4px;display:inline-flex;align-items:center;justify-content:center;background:color-mix(in srgb,var(--c) 12%,transparent);flex:none}
h2 .ic svg{width:16px;height:16px;fill:none;stroke:var(--c);stroke-width:2;stroke-linecap:round;stroke-linejoin:round}
h3{font-size:20px;font-weight:600;letter-spacing:-0.03em;color:var(--ink);margin:0 0 8px;text-wrap:balance}
p{margin:0 0 14px}
strong{font-weight:600;color:var(--ink)}
code,.mono{font-family:"JetBrains Mono",ui-monospace,Consolas,monospace;font-size:.9em;font-variant-numeric:tabular-nums}
p code,li code,td code{background:var(--sub);border:1px solid var(--line);border-radius:4px;padding:0 4px}
pre{background:#0F161E;color:#D9DFE5;border-radius:4px;padding:14px 16px;overflow:auto;margin:0 0 16px;font-size:14px;line-height:1.55}
pre code{font-size:inherit}
pre .c{color:#8FA3B8}
figure{margin:6px 0 18px;border:1px solid var(--line);border-radius:4px;background:var(--bg);padding:12px}
figure svg{display:block;width:100%;height:auto}
figure.map{background:var(--sub)}
svg text{font-family:Onest,system-ui,sans-serif;font-size:13px;fill:var(--body)}
svg .t-s{font-size:11.5px;fill:var(--muted)}
svg .t-b{font-weight:600;fill:var(--ink)}
svg .t-m{font-family:"JetBrains Mono",Consolas,monospace;font-size:12px}
svg .t-red{fill:var(--err)} svg .t-blue{fill:var(--out)} svg .t-sand{fill:var(--sandtx)} svg .t-ok{fill:var(--ok)}
svg .bx{fill:var(--bg);stroke:var(--line2);stroke-width:1}
svg .bx2{fill:var(--sub);stroke:var(--line2);stroke-width:1}
svg .hl{fill:var(--sandbg);stroke:#C9A96E;stroke-width:1.5}
svg .badbx{fill:var(--badbg);stroke:var(--err);stroke-width:1.2}
svg .okbx{fill:var(--okbg);stroke:var(--ok);stroke-width:1.2}
svg .zone{fill:none;stroke:var(--line2);stroke-dasharray:4 4}
svg .a-out{stroke:var(--out);stroke-width:1.6;fill:none;marker-end:url(#m-out)}
svg .a-back{stroke:var(--back);stroke-width:1.6;fill:none;marker-end:url(#m-back)}
svg .a-bad{stroke:var(--err);stroke-width:1.6;fill:none;marker-end:url(#m-bad)}
svg .a-ink{stroke:var(--muted);stroke-width:1.3;fill:none;marker-end:url(#m-ink)}
svg .dash{stroke-dasharray:5 4}
.key{background:var(--sandbg);border:1px solid var(--sandbd);border-radius:4px;padding:14px 16px;margin:4px 0 18px}
.key b{display:block;color:var(--sandtx);font-weight:600;margin-bottom:4px}
.key p:last-child{margin:0}
table{width:100%;border-collapse:collapse;margin:0 0 18px;font-size:15px}
th,td{border:1px solid var(--line);padding:7px 10px;text-align:left;vertical-align:top}
th{background:var(--sub);color:var(--ink);font-weight:500}
td.n{font-family:"JetBrains Mono",Consolas,monospace;font-variant-numeric:tabular-nums}
ol,ul{padding-left:22px;margin:0 0 16px} li{margin:0 0 6px}
.fix{border:1px solid var(--line);border-radius:4px;padding:12px 14px;margin:0 0 10px}
.fix b{color:var(--ink);font-weight:600}
.fix .rm{display:block;color:var(--ok);font-size:14px;margin-top:4px}
dl.terms{margin:0}
dl.terms div{border-top:1px solid var(--line);padding:9px 0}
dl.terms dt{color:var(--term);font-weight:600;display:inline}
dl.terms dt::after{content:" — ";color:var(--subtle);font-weight:400}
dl.terms dd{display:inline;margin:0}
dl.terms .avoid{display:block;color:var(--subtle);font-size:14px}
.q{border:1px solid var(--line);border-radius:4px;padding:14px;margin:0 0 14px}
.q p{color:var(--ink);font-weight:500}
.q button{display:block;width:100%;text-align:left;background:var(--bg);color:var(--body);border:1px solid var(--line2);border-radius:4px;padding:9px 12px;margin:0 0 8px;font:inherit;cursor:pointer}
.q button:hover{background:var(--sub)}
.q button:focus-visible{outline:2px solid var(--focus);outline-offset:2px}
.q button.right{background:var(--okbg);border-color:var(--ok);color:var(--ok)}
.q button.wrong{background:var(--badbg);border-color:var(--bad);color:var(--bad)}
.q .why{display:none;border-top:1px solid var(--line);padding-top:10px;margin-top:4px}
.q.done .why{display:block}
.src li .next{display:inline-block;background:var(--sandbg);border:1px solid var(--sandbd);color:var(--sandtx);border-radius:4px;font-size:12px;padding:0 6px;margin-left:6px}
a{color:var(--focus)}
nav.pn{display:flex;justify-content:space-between;gap:12px;margin-top:48px;border-top:1px solid var(--line);padding-top:16px;font-size:15px}
.say{border-bottom:1px dashed var(--line2)}
.spk{border:1px solid var(--line2);background:var(--bg);border-radius:4px;font-size:12px;line-height:1;padding:3px 5px;margin-left:5px;cursor:pointer;vertical-align:1px}
.spk:hover{background:var(--sub)}
.spk:focus-visible{outline:2px solid var(--focus);outline-offset:2px}
@media print{.spk{display:none}.q .why{display:block}.q button{break-inside:avoid}nav.pn{display:none}figure{break-inside:avoid}}
"""

MARKERS = """<svg width="0" height="0" style="position:absolute" aria-hidden="true"><defs>
<marker id="m-out" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0 10 5 0 10z" fill="#3767A8"/></marker>
<marker id="m-back" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0 10 5 0 10z" fill="#C9A96E"/></marker>
<marker id="m-bad" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0 10 5 0 10z" fill="#B83A31"/></marker>
<marker id="m-ink" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0 10 5 0 10z" fill="#4A5D72"/></marker>
</defs></svg>"""

JS = """<script>
(function(){
  if(!('speechSynthesis' in window))return;
  function voice(){var v=speechSynthesis.getVoices();return v.find(function(x){return /^en-US/.test(x.lang)})||v.find(function(x){return /^en/.test(x.lang)});}
  document.querySelectorAll('.say').forEach(function(el){
    var b=document.createElement('button');b.className='spk';b.type='button';b.textContent='🔊';
    b.setAttribute('aria-label','Ouvir: '+el.textContent);
    b.addEventListener('click',function(){speechSynthesis.cancel();var u=new SpeechSynthesisUtterance(el.dataset.say||el.textContent);u.lang='en-US';u.rate=0.85;var v=voice();if(v)u.voice=v;speechSynthesis.speak(u);});
    el.after(b);
  });
})();
document.querySelectorAll('.q').forEach(function(q){
  q.querySelectorAll('button').forEach(function(b){
    b.addEventListener('click',function(){
      q.querySelectorAll('button').forEach(function(x){x.classList.remove('right','wrong')});
      b.classList.add(b.dataset.ok?'right':'wrong');
      if(!b.dataset.ok){var r=q.querySelector('button[data-ok]');r&&r.classList.add('right')}
      q.classList.add('done');
    });
  });
});
</script>"""

HEAD = """<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="color-scheme" content="light">
<title>{title}</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Onest:wght@400;500;600;700&family=Oxanium:wght@600&family=JetBrains+Mono:wght@400;500&display=swap" rel="stylesheet">
<style>{css}</style></head><body>{markers}<main>
"""

H2_RE = re.compile(r'<h2 c="(\w+)" i="(\w+)">(.*?)</h2>')


def expand_h2(match: re.Match) -> str:
    color, icon, text = match.group(1), match.group(2), match.group(3)
    svg = f'<svg viewBox="0 0 24 24" aria-hidden="true">{ICONS[icon]}</svg>'
    return f'<h2 style="--c:{COLORS[color]}"><span class="ic">{svg}</span>{text}</h2>'


def nav_html(index: int) -> str:
    parts = []
    if index > 0:
        slug, name = LESSONS[index - 1]
        parts.append(f'<a href="../{slug}/lesson.html">← {index}. {name}</a>')
    else:
        parts.append('<a href="../index.html">← Índice da série</a>')
    if index < len(LESSONS) - 1:
        slug, name = LESSONS[index + 1]
        parts.append(f'<a href="../{slug}/lesson.html">{index + 2}. {name} →</a>')
    else:
        parts.append('<a href="../index.html">Índice da série →</a>')
    return f'<nav class="pn">{"".join(parts)}</nav>'


def build_lesson(index: int, src_dir: Path, out_dir: Path) -> None:
    slug, name = LESSONS[index]
    raw = (src_dir / f"{slug}.html").read_text(encoding="utf-8")
    meta = re.match(r"<!--title: (.*?) \| (.*?)-->\n", raw)
    if not meta:
        raise ValueError(f"{slug}: missing title comment")
    title, promise = meta.group(1), meta.group(2)
    body = H2_RE.sub(expand_h2, raw[meta.end():])
    series = (f'<div class="series"><a href="../index.html">Arquitetura de Software</a>'
              f' · Lição {index + 1} de {len(LESSONS)}</div>')
    html = (HEAD.format(title=title, css=CSS, markers=MARKERS) + series
            + f"<h1>{title}</h1><p class=\"promise\">{promise}</p>\n"
            + body + nav_html(index) + "</main>" + JS + "</body></html>\n")
    target = out_dir / slug / "lesson.html"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(html, encoding="utf-8")
    print("wrote", target)


def build_index(out_dir: Path) -> None:
    items = "".join(
        f'<li><a href="{slug}/lesson.html">{name}</a></li>' for slug, name in LESSONS)
    body = ('<div class="series">Série de lições</div>'
            '<h1>Arquitetura de Software: do primeiro estilo à nuvem</h1>'
            '<p class="promise">Vinte e quatro lições, em ordem: estilos, APIs, serviços e dados, governança, eventos e nuvem. Cada lição parte do problema que obriga o conceito a existir.</p>'
            f'<ol>{items}</ol>')
    html = (HEAD.format(title="Arquitetura de Software",
                        css=CSS, markers="") + body + "</main></body></html>\n")
    (out_dir / "index.html").write_text(html, encoding="utf-8")
    print("wrote index")


def main() -> None:
    src_dir, out_dir = Path(sys.argv[1]), Path(sys.argv[2])
    only = sys.argv[3:]
    for i, (slug, _) in enumerate(LESSONS):
        if (src_dir / f"{slug}.html").exists() and (not only or slug[:2] in only):
            build_lesson(i, src_dir, out_dir)
    build_index(out_dir)


if __name__ == "__main__":
    main()
