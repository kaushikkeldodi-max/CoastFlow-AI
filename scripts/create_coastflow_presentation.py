from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

OUT = r"D:\CoastFlow-AI\CoastFlow_AI_Project_Presentation.pptx"
prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)

NAVY = RGBColor(2, 6, 23)
PANEL = RGBColor(15, 23, 42)
PANEL2 = RGBColor(20, 35, 58)
CYAN = RGBColor(34, 211, 238)
TEAL = RGBColor(45, 212, 191)
AMBER = RGBColor(245, 158, 11)
WHITE = RGBColor(241, 245, 249)
MUTED = RGBColor(148, 163, 184)
RED = RGBColor(248, 113, 113)

def rect(slide, x, y, w, h, fill=PANEL, line=None, radius=False):
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid(); shape.fill.fore_color.rgb = fill
    shape.line.color.rgb = line or fill
    if radius:
        shape.adjustments[0] = 0.12
    return shape

def text(slide, value, x, y, w, h, size=18, color=WHITE, bold=False, align=PP_ALIGN.LEFT, font='Aptos'):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame; tf.clear(); tf.word_wrap = True; tf.margin_left = 0; tf.margin_right = 0
    p = tf.paragraphs[0]; p.alignment = align
    run = p.add_run(); run.text = value; run.font.name = font; run.font.size = Pt(size); run.font.bold = bold; run.font.color.rgb = color
    return box

def bullet_list(slide, items, x, y, w, h, size=16, color=WHITE):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h)); tf = box.text_frame; tf.clear(); tf.word_wrap = True
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph(); p.text = item; p.level = 0; p.font.name = 'Aptos'; p.font.size = Pt(size); p.font.color.rgb = color; p.space_after = Pt(9); p.bullet = True
    return box

def base(title, kicker, number):
    slide = prs.slides.add_slide(prs.slide_layouts[6]); slide.background.fill.solid(); slide.background.fill.fore_color.rgb = NAVY
    rect(slide, 0, 0, 13.333, 0.08, CYAN)
    text(slide, 'COASTFLOW AI  /  MARITIME OPERATIONS INTELLIGENCE', 0.6, 0.35, 8, 0.25, 9, CYAN, True)
    text(slide, title, 0.6, 0.72, 11.5, 0.55, 27, WHITE, True)
    text(slide, kicker, 0.6, 1.32, 11.5, 0.35, 11, MUTED)
    text(slide, f'{number:02d}', 12.2, 0.42, 0.55, 0.3, 12, CYAN, True, PP_ALIGN.RIGHT)
    return slide

def card(slide, title, body, x, y, w, h, accent=CYAN):
    rect(slide, x, y, w, h, PANEL, PANEL2, True); rect(slide, x, y, 0.06, h, accent)
    text(slide, title, x+0.25, y+0.22, w-0.45, 0.28, 13, accent, True)
    text(slide, body, x+0.25, y+0.62, w-0.45, h-0.8, 12, WHITE)

# 1
s = base('CoastFlow AI', 'A real-time decision-support platform for safer, more efficient coastal logistics', 1)
text(s, 'From vessel movement to inland delivery', 0.7, 2.05, 7.2, 0.65, 30, WHITE, True)
text(s, 'Connecting ports, ships, weather, cargo, contacts, warehouses and trucks in one operational view.', 0.72, 2.85, 6.2, 0.7, 17, MUTED)
rect(s, 8.1, 1.9, 4.4, 3.9, PANEL, PANEL2, True)
text(s, 'COASTAL FLOW', 8.55, 2.35, 3.5, 0.35, 14, CYAN, True, PP_ALIGN.CENTER)
for i, label in enumerate(['Ports', 'Vessels', 'Weather', 'Cargo', 'Trucks']):
    y = 2.95 + i * 0.47; rect(s, 8.9, y, 2.8, 0.3, PANEL2, PANEL2, True); text(s, label, 9.1, y+0.06, 2.4, 0.18, 10, WHITE, True, PP_ALIGN.CENTER)
text(s, 'Project presentation  |  CoastFlow AI', 0.72, 6.6, 6, 0.3, 11, CYAN)

# 2
s = base('The problem', 'Maritime operations are fragmented, reactive and difficult to coordinate', 2)
card(s, '01  VISIBILITY GAPS', 'AIS, weather, port and warehouse data often live in separate systems. Teams lose time switching between tools.', 0.7, 2.0, 3.75, 2.1, CYAN)
card(s, '02  DELAY RISK', 'Late departures, congestion, weather and uncertain ETA estimates create cascading disruption across the supply chain.', 4.8, 2.0, 3.75, 2.1, AMBER)
card(s, '03  CARGO CONTROL', 'High-value and sensitive cargo needs evidence, image records, seals and clear coordination between stakeholders.', 8.9, 2.0, 3.75, 2.1, TEAL)
text(s, 'Operational question', 0.75, 5.0, 2.5, 0.3, 13, CYAN, True)
text(s, 'How can teams make faster, safer decisions before a small delay becomes a network-wide problem?', 0.75, 5.4, 11.5, 0.7, 25, WHITE, True)

# 3
s = base('The CoastFlow solution', 'One operational picture with live signals, predictive insight and coordinated action', 3)
layers = [('Observe', 'AIS streams, ports, warehouses, weather and cargo evidence', CYAN), ('Predict', 'ETA accuracy, demand forecast, weather risk and alerts', AMBER), ('Coordinate', 'Contacts, alert threads, role tagging and operational updates', TEAL), ('Act', 'Route optimization, truck tracking, simulations and recommendations', RGBColor(167,139,250))]
for i, (title, body, color) in enumerate(layers):
    x = 0.8 + i * 3.05; rect(s, x, 2.15, 2.65, 2.6, PANEL, PANEL2, True); rect(s, x, 2.15, 2.65, 0.12, color); text(s, title, x+0.25, 2.55, 2.1, 0.35, 18, color, True); text(s, body, x+0.25, 3.15, 2.1, 1.1, 13, WHITE)
    if i < 3: text(s, '→', x+2.72, 3.1, 0.35, 0.35, 24, MUTED, True, PP_ALIGN.CENTER)
text(s, 'Designed for Port Ops, Shipping Lines, Warehouses and Trucking teams.', 0.8, 5.55, 10.8, 0.35, 16, MUTED)

# 4
s = base('Platform capabilities', 'The existing dashboard brings the operational workflow together', 4)
items = [('Live vessel tracking', 'WebSocket AIS updates, vessel markers, speed, heading and destination', CYAN), ('Dashboard summary', 'Vessels tracked, alerts, ETA accuracy and fuel/cost savings', AMBER), ('Contacts & coordination', 'Role-filtered directory with alert-linked message threads', TEAL), ('Cargo evidence', 'Cargo records, high-value flags and image evidence uploads', RGBColor(167,139,250)), ('Inland trucks', 'Road-route simulation, live markers, warehouse delivery status', RGBColor(251,146,60)), ('Forecast & simulation', 'Weather outlook, departure/arrival estimates and what-if scenarios', RED)]
for i, (title, body, color) in enumerate(items):
    x = 0.75 + (i % 3) * 4.15; y = 2.0 + (i // 3) * 2.0; card(s, title, body, x, y, 3.65, 1.55, color)

# 5
s = base('Coastal route optimization', 'A practical planning workflow for comparing distance, time, fuel, emissions and risk', 5)
text(s, 'CONFIGURE', 0.8, 2.0, 2.0, 0.3, 12, CYAN, True); text(s, 'COMPUTE', 4.4, 2.0, 2.0, 0.3, 12, AMBER, True); text(s, 'COMPARE', 7.95, 2.0, 2.0, 0.3, 12, TEAL, True); text(s, 'DECIDE', 11.0, 2.0, 1.5, 0.3, 12, RGBColor(167,139,250), True)
for i, (x, label) in enumerate([(0.8,'Ports + speed + sea state'), (4.4,'Route geometry + ETA'), (7.95,'Blue vs dashed route'), (11.0,'Risk-aware plan')]):
    rect(s, x, 2.55, 2.55 if i < 3 else 1.7, 1.25, PANEL, PANEL2, True); text(s, label, x+0.18, 2.88, (2.2 if i < 3 else 1.35), 0.55, 13, WHITE, True, PP_ALIGN.CENTER)
text(s, 'Outputs', 0.8, 4.55, 1.5, 0.3, 13, CYAN, True)
bullet_list(s, ['Distance in nautical miles and voyage time', 'Fuel and CO₂ model estimates', 'Low / Medium / High route risk', 'Waypoint table, ETA and recent route history'], 0.85, 5.0, 5.6, 1.25, 14)
card(s, 'Important limitation', 'Weather scenarios are clearly labelled when live weather data is unavailable. Final planning must use approved nautical charts and official marine warnings.', 7.1, 4.55, 5.15, 1.55, AMBER)

# 6
s = base('Technical architecture', 'A modular full-stack design supports real-time updates and graceful fallbacks', 6)
arch = [('Frontend', 'React · Leaflet · responsive panels\nWebSocket hooks · local history', CYAN), ('API layer', 'FastAPI · REST endpoints\nValidation · error handling', AMBER), ('Services', 'AIS + truck simulators\nETA · risk · routing', TEAL), ('Data', 'PostgreSQL + PostGIS\nCargo · contacts · alerts', RGBColor(167,139,250))]
for i, (title, body, color) in enumerate(arch):
    x = 0.8 + i * 3.05; rect(s, x, 2.15, 2.55, 2.1, PANEL, PANEL2, True); text(s, title, x+0.2, 2.45, 2.15, 0.3, 16, color, True, PP_ALIGN.CENTER); text(s, body, x+0.25, 3.05, 2.05, 0.8, 12, WHITE, False, PP_ALIGN.CENTER)
    if i < 3: text(s, '↔', x+2.6, 3.0, 0.4, 0.4, 22, MUTED, True, PP_ALIGN.CENTER)
text(s, 'Reliability principle', 0.8, 5.05, 2.0, 0.3, 13, CYAN, True); text(s, 'When external feeds are unavailable, the interface shows connection state, loading states and labelled fallback estimates instead of hiding uncertainty.', 0.8, 5.45, 11.5, 0.55, 18, WHITE, True)

# 7
s = base('Expected impact & demo flow', 'A focused workflow turns data into an operational decision', 7)
demo = [('1', 'Open dashboard', 'See live vessels, alerts and role-specific summary'), ('2', 'Inspect risk', 'Open voyage forecast, weather context and alert thread'), ('3', 'Optimize route', 'Compare coastal alternatives and select a plan'), ('4', 'Coordinate action', 'Tag contacts, preserve cargo evidence and dispatch trucks')]
for i, (num, title, body) in enumerate(demo):
    y = 1.95 + i * 1.05; rect(s, 0.8, y, 0.52, 0.52, CYAN, CYAN, True); text(s, num, 0.8, y+0.1, 0.52, 0.25, 13, NAVY, True, PP_ALIGN.CENTER); text(s, title, 1.55, y+0.02, 2.25, 0.25, 15, WHITE, True); text(s, body, 4.0, y+0.02, 7.5, 0.3, 13, MUTED)
card(s, 'Operational value', 'Earlier awareness of delays\nBetter cross-team coordination\nMore consistent route decisions\nTraceable cargo and response evidence', 0.8, 6.0, 5.1, 1.0, TEAL)
card(s, 'Success measures', 'ETA accuracy · response time · avoided delay hours · fuel saved · cargo exceptions resolved', 6.3, 6.0, 5.95, 1.0, AMBER)

# 8
s = base('Future scope', 'From decision support to continuously learning maritime orchestration', 8)
future = [('Live weather intelligence', 'Connect official marine forecasts, wave height, wind, currents and warning feeds with timestamps and source attribution.', CYAN), ('Chart-aware navigation', 'Integrate approved nautical chart layers, restricted areas, draft limits and route validation workflows.', AMBER), ('Smarter optimization', 'Use vessel-specific fuel curves, traffic congestion, port queues and multi-objective optimization.', TEAL), ('Predictive network control', 'Forecast disruptions across vessels, trucks and warehouses; recommend coordinated recovery actions.', RGBColor(167,139,250))]
for i, (title, body) in enumerate(future):
    x = 0.8 + (i % 2) * 6.05; y = 2.0 + (i // 2) * 1.85; card(s, title, body, x, y, 5.55, 1.45, future[i][2])
text(s, 'Closing message', 0.8, 6.2, 2, 0.3, 13, CYAN, True); text(s, 'CoastFlow AI makes coastal logistics more visible, explainable and coordinated—while keeping human judgment at the centre of every voyage.', 0.8, 6.55, 11.5, 0.5, 20, WHITE, True)

prs.save(OUT)
print(OUT)
