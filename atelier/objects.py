"""Original exhibit illustrations. Each uses the same 720 by 600 artboard."""

from html import escape

TONES = {
    "jade": ("#173f3f", "#47726b", "#114e46"),
    "umber": ("#763726", "#bd7344", "#7a4023"),
    "coral": ("#e59165", "#fdb769", "#ab512d"),
    "aqua": ("#629995", "#a2cbc4", "#2b635b"),
    "clay": ("#a6614e", "#cd8964", "#81412d"),
    "iris": ("#36485f", "#657b98", "#3b5069"),
}


def petal(i):
    return f'<g transform="rotate({45 * i})"><path d="M0 -38C-39 -62 -39 -129 0 -145 C39 -129 39 -62 0 -38Z" fill="url(#glaze)" stroke="url(#gold)" stroke-width="7"/><path d="M0 -123Q-25 -89 0 -60 Q-10 -95 0 -123" fill="#97ead1"/><circle cx="60" cy="-144" r="4" fill="#ffe59d"/></g>'


def jewel():
    loops = "".join(
        f'<ellipse cx="{xpos}" cy="{71 + i * 10}" rx="{3 + i % 2 * 3}" ry="8" fill="none" stroke="url(#gold)" stroke-width="3" transform="rotate({-s * 33} {xpos} {71 + i * 10})"/>'
        for s in (-1, 1)
        for i in range(-10, 10)
        for xpos in [360 + s * (62 - i * 6)]
    )
    return f"""
      <ellipse cx="366" cy="519" rx="181" ry="17" fill="#051f21" opacity=".44" filter="url(#soft)"/>
      {loops}
      <ellipse cx="360" cy="168" rx="14" ry="22" stroke="url(#gold)" stroke-width="10" fill="none"/>
      <g transform="translate(360 340) rotate(-11)">
        <circle cy="7" r="171" fill="#865622"/>
        <circle r="169" fill="#06423a" stroke="url(#gold)" stroke-width="10"/>
        <circle r="156" fill="none" stroke="#f4bd53" stroke-width="2" stroke-dasharray="2 5"/>
        {"".join(petal(i) for i in range(8))}
        <circle r="40" fill="url(#gold)"/>
        <circle r="33" fill="url(#glaze)"/>
        <path d="M-22 -8L-10 -21L12 -19L22 2L8 21L-8 20L-21 5Z" fill="#1eae95"/>
        <path d="M-22 -8L-10 -21L12 -19L1 -13Z" fill="#a1efdb"/>
      </g>"""


def wood():
    grain = "".join(
        f'<path d="M0 {i}Q100 {i - 16} 200 {i + 4}T370 {i - 4}" fill="none" stroke="#63301a" stroke-width="{1.5 if i % 3 else 3}" opacity=".22"/>'
        for i in range(16, 230, 11)
    )
    return f"""
    <path d="M93 417L317 487L629 402 399 306Z" fill="#512213" opacity=".68" filter="url(#soft)"/>
    <path d="M117 260L398 183L606 273L319 358Z" fill="#8b482b"/>
    <path d="M117 260V401L319 475V339Z" fill="#522119"/>
    <path d="M319 339V475L606 404V265Z" fill="#85412b"/>
    <path d="M128 330L316 405L596 332" fill="none" stroke="#fdb463" stroke-width="4" opacity=".5"/>
    <path d="M117 287L319 362L606 288" fill="none" stroke="#361810" stroke-width="10"/>
    <g transform="matrix(.78 -.205 .83 .31 112 249)">
      <rect width="370" height="245" rx="9" fill="url(#wood)"/>
      {grain}
      <rect x="19" y="18" width="332" height="207" rx="8" fill="none" stroke="#652a15" stroke-width="4"/>
      <g transform="translate(186 121) scale(.62)">
        {"".join(f'<path d="M0 -15C-38 -73 -48 -139 0 -142C40 -116 46 -67 0 -15Z" transform="rotate({30 * i})" stroke="#602310" fill="#e09d59" stroke-width="5"/>' for i in range(12))}
        <circle r="18" fill="url(#gold)"/>
      </g>
    </g>
    <path d="M112 249L315 324V366L112 291Z" fill="#86472e"/>
    <path d="M315 324L604 248V290L315 366Z" fill="#ac6633"/>
    <path d="M435 316v36l40 -10v-36z" fill="url(#gold)" stroke="#562d1a" stroke-width="3"/>
    <circle cx="454" cy="325" r="6" fill="#6b4122"/>
    """


def shoes():
    laces = "".join(
        f'<path d="M{322 - 24 * i} {212 + i * 15}l44 26" stroke="#5d3526" stroke-width="17"/><path d="M{322 - 24 * i} {209 + i * 15}l44 26" stroke="#fff2d5" stroke-width="11"/>'
        for i in range(5)
    )
    return f"""
    <ellipse cx="361" cy="442" rx="260" ry="28" fill="#643520" opacity=".5" filter="url(#soft)"/>
    <g transform="rotate(-9 350 340)" stroke-linecap="round" stroke-linejoin="round">
    <path d="M517 212Q601 127 574 240" stroke="#995038" fill="none" stroke-width="19"/>
    <path d="M112 327Q128 302 205 289L324 184L392 195Q438 257 477 212Q559 148 579 232L607 365Q612 408 554 413L194 421Q89 416 112 327Z" fill="#f5e7c9" stroke="#763c2b" stroke-width="4"/>
    <path d="M376 203Q451 244 489 205Q542 174 566 210Q507 207 481 248Q426 279 376 203" fill="#51392f"/>
    <path d="M204 289L324 184L389 191L329 272L242 323Z" fill="#c89662"/>
    <path d="M105 340Q134 296 211 286Q262 316 241 367L105 379Z" fill="#fff5e0"/>
    <path d="M303 359Q348 289 396 286T521 229L548 276Q497 324 407 321Q370 319 350 369Z" fill="#c75027"/>
    <path d="M549 216Q529 307 510 345L599 338L578 244Q571 218 549 216" fill="#d2713f"/>
    <path d="M265 355L276 313L391 224 M520 334L550 239 M143 323Q202 290 224 306" fill="none" stroke="#996d49" stroke-width="3" stroke-dasharray="5 6"/>
    {laces}
    <path d="M106 348Q124 379 234 370L605 333Q643 400 601 412L235 439Q68 438 106 348Z" fill="#fff8e4" stroke="#794835" stroke-width="4"/>
    <path d="M96 389Q109 418 213 413L612 379" fill="none" stroke="#ae4823" stroke-width="6"/>
    <path d="M127 424Q162 442 253 434L590 411" fill="none" stroke="#995535" stroke-dasharray="7 6" stroke-width="10"/>
    </g>"""


def care():
    return """
    <ellipse cx="344" cy="483" rx="223" ry="32" fill="#17544e" opacity=".52" filter="url(#soft)"/>
    <g transform="rotate(8 380 290)" stroke-linejoin="round">
    <rect x="143" y="132" width="420" height="350" rx="61" fill="#1e5955"/>
    <rect x="138" y="118" width="420" height="352" rx="62" fill="#317c74" stroke="#174b48" stroke-width="5"/>
    <rect x="153" y="135" width="390" height="322" rx="53" stroke="#a5d9c6" stroke-dasharray="5 6" stroke-width="2" fill="none"/>
    <rect x="268" y="59" width="149" height="98" rx="38" fill="none" stroke="#fef1cf" stroke-width="23"/>
    <path d="M183 205 Q180 183 204 183H335V391H180Z" fill="#e8deb4"/>
    <path d="M363 183H481Q515 183 515 220V383H364Z" fill="#b9e2d1"/>
    <path d="M364 297H516V421H364Z" fill="#8ed6c0" stroke="#2e8479" stroke-width="4"/>
    <path d="M180 271Q249 310 335 271V421H180Z" fill="#f7a15b" stroke="#ffffff" stroke-width="4"/>
    <path d="M223 359H291M397 249H477M396 364H479" stroke="#fff" stroke-width="9" stroke-linecap="round" opacity=".8"/>
    <path d="M548 285H589V326H548" fill="#ecc377"/>
    <path d="M570 315l15 38" stroke="#fbf6d4" stroke-width="13" stroke-linecap="round"/>
    </g>"""


def relief():
    crests = "".join(
        f'<path d="M172 {y}Q250 {y - 100} 353 {y - 19}T566 {y - 46}" stroke="#8d4628" stroke-width="16"/><path d="M172 {y - 6}Q250 {y - 106} 353 {y - 25}T566 {y - 52}" stroke="#f6c98c" stroke-width="9"/>'
        for y in range(309, 521, 36)
    )
    return f"""
    <defs><clipPath id="disc"><circle cx="360" cy="280" r="176"/></clipPath></defs>
    <ellipse cx="360" cy="510" rx="198" ry="21" fill="#452213" opacity=".5" filter="url(#soft)"/>
    <path d="M239 496L278 450L453 450L494 496V509H239Z" fill="#562915"/>
    <circle cx="365" cy="289" r="200" fill="#74331d"/>
    <circle cx="360" cy="280" r="199" fill="url(#wood)" stroke="#efb46a" stroke-width="5"/>
    <circle cx="360" cy="280" r="180" fill="#9c4b23" stroke="#5c2c16" stroke-width="6"/>
    <circle cx="393" cy="206" r="66" fill="#753520"/>
    <circle cx="389" cy="198" r="66" fill="#f1ba78"/>
    <g clip-path="url(#disc)" fill="none">{crests}</g>
    <path d="M274 496L263 439M447 496L458 439" stroke="#7c3821" stroke-width="24" stroke-linecap="round"/>
    """


def braid():
    cords = []
    for i in range(15):
        for j in range(15):
            dark = (i + j) % 2 == 0
            colour = (
                ("#2a4960" if dark else "#f5c27e")
                if ((abs(i - 7) + abs(j - 7)) // 3) % 2
                else ("#719691" if dark else "#ffedbd")
            )
            cords.append(
                f'<rect x="{i * 24}" y="{j * 24}" width="23" height="26" rx="5" fill="{colour}" transform="rotate({90 if dark else 0} {12 + i * 24} {12 + j * 24})"/>'
            )
    return f"""
    <g transform="translate(360 301) rotate(-14) translate(-180 -180)">
    <rect x="-10" y="13" width="390" height="384" rx="16" fill="#142b46" opacity=".67" filter="url(#soft)"/>
    <path d="M2 -16v394 M359 -16v394" stroke="#f9dbaf" stroke-width="44" stroke-dasharray="5 6"/>
    <rect x="-8" y="-8" width="376" height="376" rx="8" fill="#244158"/>
    {"".join(cords)}
    <rect x="5" y="5" width="350" height="350" rx="5" stroke="#fff2bc" stroke-width="3" stroke-dasharray="3 5" fill="none"/>
    </g>"""


SCENES = {
    "jewel": jewel,
    "wood": wood,
    "shoes": shoes,
    "care": care,
    "relief": relief,
    "braid": braid,
}


def art(p):
    a, b, _ = TONES[p["tone"]]
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="720" height="600" viewBox="0 0 720 600" role="img">
<title>{escape(p["sku"])}</title>
<defs>
<linearGradient id="back" x2=".95" y2=".86"><stop stop-color="{b}"/><stop offset="1" stop-color="{a}"/></linearGradient>
<linearGradient id="wood" x2=".54" y2=".76"><stop stop-color="#f2ba73"/><stop offset=".5" stop-color="#b16031"/><stop offset="1" stop-color="#e69950"/></linearGradient>
<linearGradient id="gold" x2=".75" y2=".7"><stop stop-color="#c57f2b"/><stop offset=".32" stop-color="#fff1b6"/><stop offset=".65" stop-color="#d09542"/><stop offset="1" stop-color="#ffda78"/></linearGradient>
<radialGradient id="glaze" cx=".28" cy=".16" r=".92"><stop stop-color="#55cbb0"/><stop offset=".56" stop-color="#06766f"/><stop offset="1" stop-color="#002e34"/></radialGradient>
<filter id="soft" x="-.5" y="-1" width="2" height="3"><feGaussianBlur stdDeviation="16"/></filter>
</defs>
<rect width="720" height="600" fill="url(#back)"/>
<path d="M0 500Q465 342 720 423V600H0Z" fill="#1a1718" opacity=".13"/>
<path d="M0 58L390 0H641L0 321Z" fill="white" opacity=".055"/>
{SCENES[p["key"]]()}
</svg>"""
