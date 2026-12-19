import os

with open("index.html", "r", encoding="utf-8") as f:
    text = f.read()

# Update button in toolbar
idx_btn = text.find('onclick="forceDynamicReplan()"')
if idx_btn != -1:
    # find surrounding <button> ... </button>
    start_btn = text.rfind("<button", 0, idx_btn)
    end_btn = text.find("</button>", idx_btn) + len("</button>")
    old_btn = text[start_btn:end_btn]
    
    new_btn = """<button class="btn-tactical primary" id="btnRouteSafe" onclick="setRouteMode('TACTICAL'); forceDynamicReplan();">
                <span>⚡</span> Tactical A* Safe Path
            </button>
            <button class="btn-tactical" id="btnRouteAdvance" style="border-color: #ffd700; color: #ffd700; font-weight: 700; background: rgba(255, 215, 0, 0.22); box-shadow: 0 0 10px rgba(255, 215, 0, 0.4);" onclick="setRouteMode('ADVANCE'); forceDynamicReplan();">
                <span style="color: #ffd700;">★</span> Safe Advance Route (4D)
            </button>"""
    text = text[:start_btn] + new_btn + text[end_btn:]
    print("Replaced toolbar button successfully!")

# Update legend
idx_leg = text.find("Dynamic A* Collision Avoidance Route")
if idx_leg != -1:
    end_item = text.find("</div>", idx_leg) + len("</div>")
    leg_addition = """
                <div class="legend-item">
                    <div class="legend-line" style="background: #ffd700; border-top: 2px dashed #ff8c00;"></div>
                    <span style="color: #ffd700; font-weight: 600;">Safe Advance Route (4D Predictive Forward Arc)</span>
                </div>"""
    text = text[:end_item] + leg_addition + text[end_item:]
    print("Added Safe Advance Route to legend successfully!")

with open("index.html", "w", encoding="utf-8") as f:
    f.write(text)

print("Updated index.html toolbar and legend!")
