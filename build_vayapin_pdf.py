#!/usr/bin/env python3
"""Generate the VayaPin council + playbook + one-pager as a polished PDF."""
from fpdf import FPDF

FONT_DIR = "/usr/share/fonts/truetype/dejavu"

# Palette
INK = (26, 32, 44)        # near-black body
ACCENT = (37, 99, 235)    # blue
ACCENT_DK = (30, 64, 175)
MUTED = (100, 116, 139)
LIGHT = (241, 245, 249)   # table zebra / box bg
RULE = (203, 213, 225)
GOOD = (22, 101, 52)
WARN = (153, 27, 27)


class PDF(FPDF):
    def __init__(self):
        super().__init__(format="A4")
        self.set_margins(20, 20, 20)
        self.set_auto_page_break(auto=True, margin=18)
        self.add_font("DJ", "", f"{FONT_DIR}/DejaVuSans.ttf")
        self.add_font("DJ", "B", f"{FONT_DIR}/DejaVuSans-Bold.ttf")
        self.add_font("MONO", "", f"{FONT_DIR}/DejaVuSansMono.ttf")
        self.set_text_color(*INK)

    def footer(self):
        self.set_y(-15)
        self.set_font("DJ", "", 8)
        self.set_text_color(*MUTED)
        self.cell(0, 10, "VayaPin — Confidential Strategic Brief", align="L")
        self.cell(0, 10, f"{self.page_no()}", align="R")
        self.set_text_color(*INK)

    # ---- building blocks -------------------------------------------------
    def h1(self, text, sub=None):
        self.ln(2)
        self.set_font("DJ", "B", 17)
        self.set_text_color(*ACCENT_DK)
        self.multi_cell(0, 8, text, new_x="LMARGIN", new_y="NEXT")
        if sub:
            self.set_font("DJ", "", 10.5)
            self.set_text_color(*MUTED)
            self.multi_cell(0, 5.5, sub, new_x="LMARGIN", new_y="NEXT")
        self.set_draw_color(*ACCENT)
        self.set_line_width(0.6)
        y = self.get_y() + 1.5
        self.line(20, y, 190, y)
        self.ln(5)
        self.set_text_color(*INK)

    def h2(self, text):
        self.ln(2.5)
        self.set_font("DJ", "B", 12.5)
        self.set_text_color(*ACCENT_DK)
        self.multi_cell(0, 6, text, new_x="LMARGIN", new_y="NEXT")
        self.set_text_color(*INK)
        self.ln(1)

    def h3(self, text, color=INK):
        self.ln(1)
        self.set_font("DJ", "B", 10.8)
        self.set_text_color(*color)
        self.multi_cell(0, 5.5, text, new_x="LMARGIN", new_y="NEXT")
        self.set_text_color(*INK)

    def para(self, text):
        self.set_font("DJ", "", 10)
        self.set_text_color(*INK)
        self.multi_cell(0, 5.2, text, new_x="LMARGIN", new_y="NEXT")
        self.ln(1.5)

    def bullets(self, items, marker="•"):
        self.set_font("DJ", "", 10)
        for it in items:
            x = self.get_x()
            self.set_text_color(*ACCENT)
            self.cell(6, 5.2, marker)
            self.set_text_color(*INK)
            self.multi_cell(0, 5.2, it, new_x="LMARGIN", new_y="NEXT")
        self.ln(1.5)

    def callout(self, text, accent=ACCENT):
        self.ln(1)
        self.set_font("DJ", "B", 10.5)
        x0, y0 = self.get_x(), self.get_y()
        # measure height
        self.set_xy(x0 + 6, y0 + 3)
        start = self.get_y()
        self.multi_cell(158, 5.4, text, new_x="LMARGIN", new_y="NEXT")
        h = self.get_y() - start + 6
        # draw bar + bg
        self.set_fill_color(*LIGHT)
        self.rect(20, y0, 170, h, style="F")
        self.set_fill_color(*accent)
        self.rect(20, y0, 1.6, h, style="F")
        # rewrite text on top
        self.set_xy(26, y0 + 3)
        self.set_text_color(*ACCENT_DK)
        self.multi_cell(158, 5.4, text, new_x="LMARGIN", new_y="NEXT")
        self.set_y(y0 + h + 3)
        self.set_text_color(*INK)

    def table(self, headers, rows, widths):
        # header
        self.set_font("DJ", "B", 8.8)
        self.set_fill_color(*ACCENT_DK)
        self.set_text_color(255, 255, 255)
        self.set_draw_color(*RULE)
        self.set_line_width(0.2)
        line_h = 4.6
        # render header row with wrapping
        self._row(headers, widths, line_h, fill=True, bold=True)
        # body
        self.set_text_color(*INK)
        for i, row in enumerate(rows):
            self.set_fill_color(*(LIGHT if i % 2 == 0 else (255, 255, 255)))
            self._row(row, widths, line_h, fill=True, bold=False)
        self.ln(3)

    def _row(self, cells, widths, line_h, fill, bold):
        self.set_font("DJ", "B" if bold else "", 8.6)
        # compute needed height
        heights = []
        for txt, w in zip(cells, widths):
            n = len(self.multi_cell(w, line_h, txt, dry_run=True, output="LINES",
                                    new_x="RIGHT", new_y="TOP"))
            heights.append(max(1, n))
        rh = max(heights) * line_h + 2
        # page break check
        if self.get_y() + rh > self.h - 18:
            self.add_page()
        x0 = self.get_x()
        y0 = self.get_y()
        x = x0
        for txt, w in zip(cells, widths):
            self.rect(x, y0, w, rh, style="F" if fill else "")
            self.set_xy(x + 1.5, y0 + 1)
            self.multi_cell(w - 3, line_h, txt, new_x="RIGHT", new_y="TOP")
            x += w
        self.set_xy(x0, y0 + rh)


def main():
    pdf = PDF()

    # ============ COVER ============
    pdf.add_page()
    pdf.ln(28)
    pdf.set_font("DJ", "B", 30)
    pdf.set_text_color(*ACCENT_DK)
    pdf.cell(0, 14, "VayaPin", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("DJ", "B", 15)
    pdf.set_text_color(*INK)
    pdf.cell(0, 10, "Strategic Assessment & Vertical Playbook", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(2)
    pdf.set_draw_color(*ACCENT)
    pdf.set_line_width(0.8)
    pdf.line(20, pdf.get_y(), 95, pdf.get_y())
    pdf.ln(8)
    pdf.set_font("DJ", "", 11)
    pdf.set_text_color(*MUTED)
    pdf.multi_cell(0, 6,
        "An advisory-council review of the VayaPin business idea (vayapin.com), "
        "a recommended repositioning into the last-mile delivery vertical, and a "
        "sendable one-page memo.", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(10)
    # meta box
    y0 = pdf.get_y()
    pdf.set_fill_color(*LIGHT)
    pdf.rect(20, y0, 170, 34, style="F")
    pdf.set_fill_color(*ACCENT)
    pdf.rect(20, y0, 1.6, 34, style="F")
    pdf.set_xy(26, y0 + 4)
    pdf.set_font("DJ", "", 10)
    pdf.set_text_color(*INK)
    for label, val in [
        ("Prepared for:", "Thomas — BioPay"),
        ("Subject:", "VayaPin (vayapin.com) — digital addressing / last-50m platform"),
        ("Date:", "31 May 2026"),
    ]:
        pdf.set_x(26)
        pdf.set_font("DJ", "B", 10)
        pdf.cell(34, 6.5, label)
        pdf.set_font("DJ", "", 10)
        pdf.cell(0, 6.5, val, new_x="LMARGIN", new_y="NEXT")
    pdf.ln(20)
    pdf.set_font("DJ", "", 8.5)
    pdf.set_text_color(*MUTED)
    pdf.multi_cell(0, 4.6,
        "Note: This assessment draws on public company profiles (Crunchbase, Tracxn, "
        "app-store listings) and the competitive benchmark of what3words. The live "
        "product and app blocked automated access, so figures on VayaPin's own traction "
        "are limited to public sources.", new_x="LMARGIN", new_y="NEXT")

    # ============ PART 1: COUNCIL ============
    pdf.add_page()
    pdf.h1("Part 1 — The Council Assessment",
           "Seven advisor perspectives on the VayaPin idea, followed by a synthesis.")

    pdf.para("The idea on the table: VayaPin turns any GPS coordinate into a short, "
             "memorable, permanent digital address (e.g. “MARIA86”) you own "
             "for life. Behind that handle you attach contact info, photos, delivery "
             "instructions, files (alarm codes, manuals), social links and one-click "
             "checkout autofill; shareable by link or QR. Founded 2020 in Copenhagen by "
             "Sascha Hillig & Claus Mikkelsen. Unfunded, ~2 employees. In short: "
             "what3words meets Linktree for places.")

    council = [
        ("The Skeptical VC — Pass (as currently shaped)",
         "The category has a body buried in it. what3words raised £50m+, took Mercedes "
         "and ITV money, and after a decade shows ~£2.1m revenue against ~£150m cumulative "
         "losses — still no profitable year. If the best-funded incumbent can't make the "
         "unit economics work, a 2-person unfunded team needs a reason it knows something "
         "they don't. Addresses are a chicken-and-egg network good; the win is distribution, "
         "not invention. I'd want a paying B2B beachhead before a cent goes in."),
        ("The Product Operator — The product is two products; pick one",
         "There is genuine cleverness: the mutable address (“MARIA86 is forever, the "
         "coordinates behind it change”) is a better primitive than what3words' fixed "
         "grid. But the feature list — addressing AND digital card AND file vault AND "
         "checkout autofill AND emergency profile — is three startups in a trenchcoat. "
         "Each extra feature dilutes the “what is this for?” answer. Pick the "
         "sharpest job-to-be-done for v1 and cut the rest."),
        ("The Market Realist — Right market, wrong center of gravity",
         "The geocoding/addressing market is ~$1.45B (2024), ~13% CAGR — real and growing. "
         "But the acute pain isn't in Copenhagen or the US, where street addressing works. "
         "It's the ~4 billion people without a reliable address, where e-commerce and "
         "delivery are exploding. VayaPin's “address of the future” messaging "
         "aims at developed-market consumers who don't feel the pain. The TAM is real; the "
         "ICP in the pitch is wrong."),
        ("The Monetization Hawk — Consumer-free + B2B-paid is the only path, and it's narrow",
         "Free consumer pins mean zero revenue from the people generating the network. "
         "Money has to come from businesses, and the proven lines are unglamorous: "
         "address-validation APIs, logistics/last-mile integration, ride-hail pickup. "
         "That's exactly where what3words pivoted (Swiftcomplete) — crowded, low-margin, "
         "enterprise-sales-heavy, dominated by Google, Loqate, Melissa, Smarty. The "
         "checkout-autofill angle collides head-on with Shop Pay, Apple Pay, Link, Fastlane."),
        ("The Risk & Moat Officer — Thin moat, real dependency risk",
         "Moat: network effects (not yet present) + a memorable-handle namespace (weak; "
         "easy to clone). Platform risk: Google and Apple own the rails and can absorb "
         "pinpoint pickup natively. Trust/privacy: aggregating home location + photos + "
         "alarm codes + delivery instructions is a honeypot; one breach is existential and "
         "GDPR exposure is non-trivial."),
        ("The Customer Advocate — There's a sticky niche even if the platform play fails",
         "Forget “global standard.” Talk to people for whom finding the spot is a "
         "daily failure: couriers hunting the right entrance, campsites/cabins/Airbnbs "
         "off-grid, event organizers, farms, marinas, construction sites, emergency "
         "call-outs. A shareable pin + arrival instructions + gate code in one link is a "
         "vitamin that feels like a painkiller. That's a wedge — a vertical SaaS, not a "
         "horizontal identity layer."),
        ("The Growth Lead — Distribution is the whole ballgame, and there's no engine yet",
         "Two people, unfunded, in a network-effects market is a structural mismatch. The "
         "only realistic loop is embedded B2B: a property manager, delivery firm or event "
         "platform that issues VayaPins to thousands of end-users, who then experience the "
         "product. Land one embed partner and you get a free top-of-funnel. Without it, "
         "organic consumer pins plateau in the low thousands."),
    ]
    for title, body in council:
        pdf.h3(title, color=ACCENT_DK)
        pdf.para(body)

    pdf.h2("Council Synthesis & Verdict")
    pdf.callout("Overall: Clever primitive, unproven business. Conditional GO — but only "
                "as a focused B2B vertical, not as “the address of the future.”")

    pdf.h3("The honest scorecard")
    pdf.table(
        ["Dimension", "Score", "Read"],
        [
            ["Idea quality", "7/10", "The mutable address is a genuinely better primitive than what3words"],
            ["Market size", "8/10", "~$1.45B, ~13% CAGR, real"],
            ["Timing", "6/10", "Delivery / e-comm tailwinds, but the category is post-hype"],
            ["Moat", "3/10", "Weak; platform-vendor-dependent"],
            ["Monetization", "3/10", "Closest comparable burned ~£150M and is still unprofitable"],
            ["Team-to-ambition fit", "2/10", "2 people, unfunded, vs. a network-effects protocol"],
        ],
        widths=[42, 18, 110],
    )

    pdf.h3("The unanimous warning", color=WARN)
    pdf.para("Do not try to be what3words. That race is run, expensively. "
             "“Build the universal global address standard” is a capital-and-"
             "distribution war a bootstrapped team cannot win. The cumulative-loss numbers "
             "are the verdict on the horizontal consumer-identity strategy.")

    pdf.h3("Where the council does see a business", color=GOOD)
    pdf.para("Collapse the trenchcoat into ONE vertical where “find the exact spot + "
             "arrival info in one link” is a painkiller, and sell it B2B:")
    pdf.bullets([
        "Last-mile delivery / field service (couriers, installers, home health)",
        "Hospitality off the grid (Airbnb hosts, cabins, campsites, marinas)",
        "Events & temporary venues (festivals, markets, pop-ups)",
    ])
    pdf.para("Each has buyers who pay per seat / per location AND who issue pins to many "
             "users — solving monetization and distribution at once.")

    pdf.h3("If this were the council's company — the next 90 days")
    pdf.bullets([
        "Pick ONE vertical and rewrite the homepage to speak only to it. Kill “address of the future.”",
        "Get 3 paying B2B design partners before adding any feature. Revenue validation > pin count.",
        "Find one embed / issuer partner (delivery firm or PM software) to seed the network for free.",
        "Cut the feature surface to: pin + arrival instructions + share link/QR. Defer the vault, social card, autofill.",
        "Confront the platform question head-on: write one paragraph on why Google/Apple won't just absorb this.",
    ], marker="→")
    pdf.callout("Bottom line: Don't fund the “one address for life” vision. Do test "
                "the focused vertical-SaaS version — it's cheap to validate and the mutable-"
                "pin tech is a legitimate edge. The idea earns a 90-day validation sprint, "
                "not a moonshot.", accent=GOOD)

    # ============ PART 2: PLAYBOOK ============
    pdf.add_page()
    pdf.h1("Part 2 — The Last-Mile Vertical Playbook",
           "Competitive teardown, go-to-market and monetization for the focused vertical.")

    pdf.h2("Competitive Teardown")
    pdf.para("The strategic question is always: why won't an incumbent crush this? Here is "
             "the honest map.")
    pdf.table(
        ["Player", "What they do", "Weakness you exploit", "Strength you can't beat"],
        [
            ["what3words", "Fixed 3m grid → 3-word address; OEM/emergency deals",
             "Immutable; no arrival instructions; weak B2B UX; ~£150M lost, distracted",
             "Brand, OEM embeds, emergency-service trust"],
            ["Google Plus Codes", "Free open grid code, built into Maps",
             "Pure geocode — no info layer, no instructions, no ownership, no tooling",
             "Ubiquity, free, in every Android"],
            ["Apple Dropped Pin", "Share a pin via link",
             "Ephemeral; no persistent handle; no business dashboard or courier workflow",
             "Default on ~1.5B iPhones"],
            ["Loqate / Smarty / Melissa", "Enterprise address-validation APIs",
             "B2B-only; no last-mile “find the door” layer; no consumer pin",
             "Deep logistics integrations, accuracy at scale"],
            ["Onfleet / Bringg / Circuit", "Courier routing & dispatch",
             "Route to an address — they inherit the wrong-door / no-instructions problem",
             "Own the dispatcher relationship"],
        ],
        widths=[30, 40, 52, 48],
    )

    pdf.h3("The defensible wedge")
    pdf.para("Nobody owns the “last 50 meters” info layer: which entrance, which "
             "gate code, where to leave it, who to call, a photo of the door. Plus Codes "
             "and what3words give a point; routing software gets the van to the street; the "
             "delivery still fails at the door. That failure has a hard cost — re-delivery, "
             "support calls, refunds, bad CSAT.")
    pdf.callout("Positioning: “Plus Codes get the van to the street. VayaPin gets the "
                "parcel to the door.”")

    pdf.h3("Why Google / Apple won't just absorb it")
    pdf.bullets([
        "It's a workflow + data-entry product (the resident maintains the gate code once, forever), not a map feature.",
        "Value is B2B integration + an end-customer-owned handle — a relationship Google has no incentive to manage.",
        "“Too small for Google, too specialized for Apple” — the classic vertical-SaaS safe harbor.",
    ])

    pdf.h2("Go-To-Market")
    pdf.h3("Phase 1 — Beachhead (Months 0–6): off-grid hospitality + independent couriers")
    pdf.bullets([
        "Why: Airbnb hosts, campsites, cabins, marinas have constant “guests can't find us” pain and are reachable self-serve; each generates repeated end-user pin views.",
        "Motion: product-led / self-serve. Host creates a permanent pin with gate code + photo + “park here” + WiFi, shared in the booking confirmation.",
        "Goal: 3–5 paying design partners + a few thousand pins with real share traffic. Prove the loop, not the scale.",
    ])
    pdf.h3("Phase 2 — Embed (Months 6–18): regional delivery & field service")
    pdf.bullets([
        "Targets: regional 3PLs, grocery/pharmacy delivery, furniture/appliance installers, home-health, food-delivery in address-poor markets.",
        "Why: failed deliveries cost them ~€10–17 each; a 20–30% reduction is a CFO-grade ROI story.",
        "Motion: inside sales + a dispatch/route-software integration (Onfleet, Circuit, Bringg) so pins flow into existing courier apps. This is the distribution multiplier.",
    ])
    pdf.h3("Phase 3 — Scale (18 months+): platform & API")
    pdf.bullets([
        "Last-50m resolution/validation API sold to e-commerce checkouts and large carriers — after proof points and data density.",
    ])
    pdf.h3("The growth loop (this is the whole engine)")
    pdf.para("Business issues pin  →  end-customer receives & views it (free, branded)  "
             "→  customer creates their own permanent pin to reuse  →  that pin "
             "works with the NEXT business that adopted VayaPin  →  more businesses "
             "adopt to read existing pins.  ↺")

    pdf.h2("Monetization Model & Pricing")
    pdf.para("Principle: consumer pins stay free (the network/distribution). Businesses pay.")
    pdf.h3("1. SaaS seats (SMB beachhead) — predictable MRR")
    pdf.table(
        ["Tier", "Price", "Who", "Includes"],
        [
            ["Free", "€0", "Individuals", "1 pin, basic share, QR"],
            ["Pro Host", "€9/mo", "Airbnb hosts, small vendors", "10 pins, branding, arrival instructions, view analytics"],
            ["Business", "€49/mo", "Couriers, field service, restaurants", "Unlimited pins, team seats, bulk issuance, branded pages"],
            ["Fleet", "€199/mo+", "Regional 3PLs", "Dispatch integration, driver handoff, failed-delivery analytics, SSO"],
        ],
        widths=[24, 22, 52, 72],
    )
    pdf.h3("2. Usage / API (the scale line) — the real ceiling")
    pdf.bullets([
        "Pin-resolution & validation API, tiered per-call (free <1k/mo, then ~€0.002–0.01/call) — the Swiftcomplete model, bundled with the arrival-info layer competitors lack.",
        "Bulk pin issuance for carriers integrating at checkout.",
    ])
    pdf.h3("3. Embed / revenue-share (the distribution line)")
    pdf.bullets([
        "Route software & booking platforms bundle VayaPin; rev-share or per-resolved-delivery micro-fee — aligning revenue with successful deliveries.",
    ])
    pdf.h3("Unit-economics sanity check")
    pdf.para("A courier doing 10,000 deliveries/mo at a 5% “can't-find-it” rate = "
             "500 failed deliveries × ~€12 = ~€6,000/mo bleeding. Cut that 30% → "
             "~€1,800/mo saved. Charging €199–499/mo is a 3–9× ROI — an easy CFO yes.")
    pdf.h3("What to avoid monetizing", color=WARN)
    pdf.bullets([
        "Checkout autofill / payments — head-on with Shop Pay / Apple Pay / Link / Fastlane. Defer indefinitely.",
        "Consumer subscriptions as the primary line — the trap that needs millions of users you won't have.",
        "In-app advertising — what3words' latest move; a tell that the core model underperforms.",
    ], marker="✕")

    # ============ PART 3: ONE-PAGER ============
    pdf.add_page()
    pdf.h1("Part 3 — One-Page Memo",
           "Investor & partner brief · May 2026 · sendable as-is.")

    pdf.h3("The problem")
    pdf.para("Routing software gets the van to the street. Then it fails at the door: wrong "
             "entrance, locked gate, no instructions, “leave at reception” "
             "confusion. Failed deliveries cost €10–17 each in re-attempts, support calls "
             "and refunds — and they rise as e-commerce and local delivery scale.")
    pdf.h3("The gap")
    pdf.para("Google Plus Codes and what3words give you a point. Validation APIs (Loqate, "
             "Smarty) verify a street address. Nobody owns the last-50-meters info layer — "
             "which door, which gate code, where to leave it, who to call, a photo of the spot.")
    pdf.h3("VayaPin")
    pdf.para("A permanent, memorable digital pin (e.g. SEASIDE-CABIN) owned by the "
             "end-customer for life. Behind it: exact coordinates plus arrival instructions, "
             "gate codes, photos and contact — shareable by link or QR. The handle never "
             "changes; the location and info behind it can.")
    pdf.callout("Plus Codes get the van to the street. VayaPin gets the parcel to the door.")

    pdf.h3("Why now / why us")
    pdf.bullets([
        "Delivery & field-service volumes growing double digits; failed-delivery cost is a board-level line item.",
        "The incumbent (what3words) is immutable, consumer-grandiose and burning cash (~£150M cumulative loss) — distracted and structurally unable to serve this workflow.",
        "This gap is too small for Google, too specialized for Apple — a vertical-SaaS safe harbor.",
    ])
    pdf.h3("Wedge & moat")
    pdf.para("Mutable, customer-owned handle + the arrival-info layer competitors lack. "
             "Defensibility compounds through an embedded-B2B loop: each business that "
             "issues pins seeds free consumer pins, which work with the next adopting "
             "business — pulling more businesses in.")
    pdf.h3("Go-to-market")
    pdf.bullets([
        "Beachhead (0–6 mo): off-grid hospitality + regional couriers/field service (Nordics first); self-serve + hands-on onboarding.",
        "Embed (6–18 mo): integrate into route software (Onfleet, Circuit, Bringg) — one integration seeds thousands of drivers.",
        "Scale (18 mo+): last-50m resolution/validation API for checkouts and large carriers.",
    ])
    pdf.h3("Business model")
    pdf.para("Consumer pins free (the network). Businesses pay: SaaS seats (€9 Host / €49 "
             "Business / €199+ Fleet), usage-based API at scale, embed rev-share tied to "
             "successful deliveries. Avoid checkout-payments and consumer subscriptions.")
    pdf.h3("Unit economics")
    pdf.para("A courier doing 10k deliveries/mo at a 5% can't-find-it rate bleeds ~€6,000/mo. "
             "A 30% reduction saves ~€1,800/mo against a €199–499 fee — a 3–9× ROI.")
    pdf.h3("The ask / next 90 days", color=GOOD)
    pdf.para("Land 3 paying design partners and prove a single number: failed-delivery rate, "
             "before vs. after. That metric retires the core risk and anchors the raise.")
    pdf.set_font("DJ", "", 9)
    pdf.set_text_color(*MUTED)
    pdf.ln(2)
    pdf.multi_cell(0, 5, "Team: Sascha Hillig, Claus Mikkelsen (founders, Copenhagen)   ·   "
                   "Contact: vayapin.com", new_x="LMARGIN", new_y="NEXT")

    pdf.ln(6)
    pdf.set_draw_color(*RULE)
    pdf.set_line_width(0.3)
    pdf.line(20, pdf.get_y(), 190, pdf.get_y())
    pdf.ln(3)
    pdf.set_font("DJ", "", 8)
    pdf.set_text_color(*MUTED)
    pdf.multi_cell(0, 4.4, "Sources: Crunchbase (VayaPin; what3words), Tracxn, Google "
                   "Play & App Store listings, Business of Apps / Wikipedia (what3words "
                   "financials). Market sizing: geocoding market ~$1.45B (2024), ~13% CAGR.",
                   new_x="LMARGIN", new_y="NEXT")

    out = "/home/user/idanna-po-matcher/VayaPin_Strategic_Brief.pdf"
    pdf.output(out)
    print("WROTE", out)


if __name__ == "__main__":
    main()
