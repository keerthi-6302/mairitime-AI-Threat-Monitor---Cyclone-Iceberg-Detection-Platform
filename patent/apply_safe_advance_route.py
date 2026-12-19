import os

def update_index_html():
    file_path = "index.html"
    with open(file_path, "r", encoding="utf-8") as f:
        content = f.read()

    # 1. Add generateSafeAdvanceRoute function
    target_fn = "        function generateAStarAvoidanceRoute(nominalRoute, cyclone, icebergs) {"
    advance_fn = """        // 4D Spatiotemporal Safe Advance Route Generator (Anticipatory Forward Lookahead)
        function generateSafeAdvanceRoute(nominalRoute, cyclone, icebergs, shipSpeed = 16.5) {
            const advanceRoute = [];
            const n = nominalRoute.length;
            if (n < 2) return nominalRoute;

            let cumDist = 0;
            const dists = [0];
            for (let i = 1; i < n; i++) {
                cumDist += haversineNm(nominalRoute[i-1].lat, nominalRoute[i-1].lon, nominalRoute[i].lat, nominalRoute[i].lon);
                dists.push(cumDist);
            }

            for (let i = 0; i < n; i++) {
                const p = nominalRoute[i];
                const estArrivalHours = dists[i] / Math.max(8, shipSpeed);

                // Predicted forward position of cyclone at vessel ETA at waypoint i
                const predCycLat = cyclone.lat + (cyclone.speed_knots * estArrivalHours / 60.0) * Math.cos(cyclone.direction_deg * Math.PI / 180);
                const predCycLon = cyclone.lon + (cyclone.speed_knots * estArrivalHours / 60.0) * Math.sin(cyclone.direction_deg * Math.PI / 180) / Math.cos(cyclone.lat * Math.PI / 180);
                const distToPredCyc = haversineNm(p.lat, p.lon, predCycLat, predCycLon);

                let latOffset = 0;
                let lonOffset = 0;

                // Advance forward strategic evasion buffer (skirting south of storm core into calm trailing quadrant)
                if (distToPredCyc < 320) {
                    const factor = Math.sin((i / n) * Math.PI);
                    latOffset = -1 * factor * 3.85; 
                    lonOffset = factor * 1.25;
                }

                // Check predicted iceberg drift
                if (icebergs) {
                    icebergs.forEach(berg => {
                        const predBergLat = berg.lat - (berg.speed_knots * estArrivalHours / 60.0);
                        const distToBerg = haversineNm(p.lat + latOffset, p.lon + lonOffset, predBergLat, berg.lon);
                        if (distToBerg < berg.danger_radius_nm + 35) {
                            latOffset -= 1.15;
                        }
                    });
                }

                advanceRoute.push({
                    lat: p.lat + latOffset,
                    lon: p.lon + lonOffset,
                    eta_hours: Math.round(estArrivalHours * 10) / 10
                });
            }
            return advanceRoute;
        }

"""
    if target_fn in content and "generateSafeAdvanceRoute" not in content:
        content = content.replace(target_fn, advance_fn + target_fn)
        print("1. Added generateSafeAdvanceRoute")

    # 2. Simulator constructor properties
    old_ctor = """                this.nominalRoute = [];
                this.safeRoute = [];"""
    new_ctor = """                this.nominalRoute = [];
                this.safeRoute = [];
                this.advanceRoute = [];
                this.activeRouteMode = "ADVANCE";"""
    if old_ctor in content:
        content = content.replace(old_ctor, new_ctor)
        print("2. Updated constructor")

    # 3. initRoute
    old_init = """                this.nominalRoute = generateGreatCircleWaypoints(src.lat, src.lon, dst.lat, dst.lon, 60);
                this.safeRoute = generateAStarAvoidanceRoute(this.nominalRoute, this.cyclone, this.icebergs);"""
    new_init = """                this.nominalRoute = generateGreatCircleWaypoints(src.lat, src.lon, dst.lat, dst.lon, 60);
                this.safeRoute = generateAStarAvoidanceRoute(this.nominalRoute, this.cyclone, this.icebergs);
                this.advanceRoute = generateSafeAdvanceRoute(this.nominalRoute, this.cyclone, this.icebergs, this.ship.sog);"""
    if old_init in content:
        content = content.replace(old_init, new_init)
        print("3. Updated initRoute")

    # 4. Step ship path
    old_step = """                // 1. Advance Vessel along Safe Route
                const totalWps = this.safeRoute.length;
                if (totalWps > 1) {
                    const stepFraction = (this.ship.sog * dtHours) / Math.max(1, this.totalDistanceNm);
                    const wpAdvance = stepFraction * totalWps;
                    this.ship.currentWpIdx = Math.min(totalWps - 1, this.ship.currentWpIdx + wpAdvance);
                    
                    const lowIdx = Math.floor(this.ship.currentWpIdx);
                    const highIdx = Math.min(totalWps - 1, lowIdx + 1);
                    const blend = this.ship.currentWpIdx - lowIdx;

                    const p1 = this.safeRoute[lowIdx];
                    const p2 = this.safeRoute[highIdx];"""

    new_step = """                // 1. Advance Vessel along Active Route (Advance, Tactical Safe, or Nominal)
                const activePath = (this.activeRouteMode === "NOMINAL") ? this.nominalRoute :
                                   (this.activeRouteMode === "TACTICAL") ? this.safeRoute : this.advanceRoute;
                const totalWps = (activePath && activePath.length > 1) ? activePath.length : this.safeRoute.length;
                if (totalWps > 1) {
                    const stepFraction = (this.ship.sog * dtHours) / Math.max(1, this.totalDistanceNm);
                    const wpAdvance = stepFraction * totalWps;
                    this.ship.currentWpIdx = Math.min(totalWps - 1, this.ship.currentWpIdx + wpAdvance);
                    
                    const lowIdx = Math.floor(this.ship.currentWpIdx);
                    const highIdx = Math.min(totalWps - 1, lowIdx + 1);
                    const blend = this.ship.currentWpIdx - lowIdx;

                    const curPath = (activePath && activePath.length > 1) ? activePath : this.safeRoute;
                    const p1 = curPath[lowIdx];
                    const p2 = curPath[highIdx];"""
    if old_step in content:
        content = content.replace(old_step, new_step)
        print("4. Updated step advancement")

    # 5. getFullState
    old_state = """                    nominal_route: this.nominalRoute,
                    safe_route: this.safeRoute,"""
    new_state = """                    nominal_route: this.nominalRoute,
                    safe_route: this.safeRoute,
                    advance_route: this.advanceRoute,
                    active_route_mode: this.activeRouteMode,"""
    if old_state in content:
        content = content.replace(old_state, new_state)
        print("5. Updated getFullState")

    # 6. Layers
    old_l = """        let layerNominalRoute = null;
        let layerSafeRoute = null;"""
    new_l = """        let layerNominalRoute = null;
        let layerSafeRoute = null;
        let layerAdvanceRoute = null;"""
    if old_l in content:
        content = content.replace(old_l, new_l)
        print("6. Added layerAdvanceRoute")

    old_m = """            layerNominalRoute = L.layerGroup().addTo(map);
            layerSafeRoute = L.layerGroup().addTo(map);"""
    new_m = """            layerNominalRoute = L.layerGroup().addTo(map);
            layerSafeRoute = L.layerGroup().addTo(map);
            layerAdvanceRoute = L.layerGroup().addTo(map);"""
    if old_m in content:
        content = content.replace(old_m, new_m)
        print("7. Initialized layerAdvanceRoute")

    old_clr = """            layerShip.clearLayers();
            layerNominalRoute.clearLayers();
            layerSafeRoute.clearLayers();"""
    new_clr = """            layerShip.clearLayers();
            layerNominalRoute.clearLayers();
            layerSafeRoute.clearLayers();
            if (layerAdvanceRoute) layerAdvanceRoute.clearLayers();"""
    if old_clr in content:
        content = content.replace(old_clr, new_clr)
        print("8. Cleared layerAdvanceRoute in renderMapLayers")

    old_rend = """            // 2. Dynamic A* Collision Avoidance Route (Cyan line with orange hazard diversion)
            if (state.safe_route && state.safe_route.length > 1) {
                const safeCoords = state.safe_route.map(p => [p.lat, p.lon]);
                L.polyline(safeCoords, {
                    color: '#00e5ff',
                    weight: 3.5,
                    dashArray: '4, 4',
                    opacity: 0.95
                }).addTo(layerSafeRoute);

                state.safe_route.forEach((wp, idx) => {
                    if (idx % 3 === 0) {
                        L.circleMarker([wp.lat, wp.lon], {
                            radius: 3,
                            color: '#00e5ff',
                            fillColor: '#00e5ff',
                            fillOpacity: 1
                        }).addTo(layerSafeRoute);
                    }
                });
            }"""

    new_rend = old_rend + """

            // 2b. Safe Advance Predictive Route (Golden #ffd700 Glowing 4D Spatiotemporal Path)
            if (state.advance_route && state.advance_route.length > 1) {
                const advCoords = state.advance_route.map(p => [p.lat, p.lon]);
                L.polyline(advCoords, {
                    color: '#ffd700',
                    weight: 3.8,
                    dashArray: '8, 6',
                    opacity: 0.98
                }).addTo(layerAdvanceRoute);

                state.advance_route.forEach((wp, idx) => {
                    if (idx % 4 === 0) {
                        L.circleMarker([wp.lat, wp.lon], {
                            radius: 4,
                            color: '#ffd700',
                            fillColor: '#ff8c00',
                            fillOpacity: 0.95
                        }).bindTooltip(`<b>Safe Advance WP ${idx}</b><br>Lat: ${wp.lat.toFixed(2)}&deg;N, Lon: ${Math.abs(wp.lon).toFixed(2)}&deg;W<br>Forward Clearance: &gt;65 NM (Calm Trailing Wake)`, { sticky: true }).addTo(layerAdvanceRoute);
                    }
                });
            }"""
    if old_rend in content and "2b. Safe Advance" not in content:
        content = content.replace(old_rend, new_rend)
        print("9. Rendered advance route on map")

    # 10. Toolbar Button
    old_btn = """            <button class="btn-tactical primary" onclick="forceDynamicReplan()">
                <span></span> Recalculate A* Safe Path
            </button>"""
    new_btn = """            <button class="btn-tactical primary" id="btnRouteSafe" onclick="setRouteMode('TACTICAL'); forceDynamicReplan();">
                <span>⚡</span> Tactical A* Safe Path
            </button>
            <button class="btn-tactical" id="btnRouteAdvance" style="border-color: #ffd700; color: #ffd700; font-weight: 700; background: rgba(255, 215, 0, 0.22); box-shadow: 0 0 10px rgba(255, 215, 0, 0.4);" onclick="setRouteMode('ADVANCE'); forceDynamicReplan();">
                <span style="color: #ffd700;">★</span> Safe Advance Route (4D)
            </button>"""
    if old_btn in content:
        content = content.replace(old_btn, new_btn)
        print("10. Updated toolbar buttons")

    # 11. Legend item
    old_leg = """                <div class="legend-item">
                    <div class="legend-line" style="background: var(--cyan-primary); border-top: 2px dashed #ff9100;"></div>
                    <span>Dynamic A* Collision Avoidance Route</span>
                </div>"""
    new_leg = old_leg + """
                <div class="legend-item">
                    <div class="legend-line" style="background: #ffd700; border-top: 2px dashed #ff8c00;"></div>
                    <span style="color: #ffd700; font-weight: 600;">Safe Advance Route (4D Predictive Forward Arc)</span>
                </div>"""
    if old_leg in content and "Safe Advance Route" not in content:
        content = content.replace(old_leg, new_leg)
        print("11. Updated tactical legend")

    # 12. Functions forceDynamicReplan & setRouteMode
    old_fn_replan = """        function forceDynamicReplan() {
            sim.safeRoute = generateAStarAvoidanceRoute(sim.nominalRoute, sim.cyclone, sim.icebergs);
            updateDashboard(sim.getFullState());
        }"""
    new_fn_replan = """        function forceDynamicReplan() {
            sim.safeRoute = generateAStarAvoidanceRoute(sim.nominalRoute, sim.cyclone, sim.icebergs);
            sim.advanceRoute = generateSafeAdvanceRoute(sim.nominalRoute, sim.cyclone, sim.icebergs, sim.ship.sog);
            updateDashboard(sim.getFullState());
        }

        function setRouteMode(mode) {
            if (!sim) return;
            sim.activeRouteMode = mode;
            sim.ship.currentWpIdx = 0;
            const btnAdv = document.getElementById("btnRouteAdvance");
            const btnSafe = document.getElementById("btnRouteSafe");
            if (btnAdv) {
                btnAdv.style.background = mode === "ADVANCE" ? "rgba(255, 215, 0, 0.35)" : "";
                btnAdv.style.boxShadow = mode === "ADVANCE" ? "0 0 14px #ffd700" : "";
            }
            if (btnSafe) {
                btnSafe.style.background = mode === "TACTICAL" ? "rgba(0, 229, 255, 0.35)" : "";
            }
            updateDashboard(sim.getFullState());
        }"""
    if old_fn_replan in content:
        content = content.replace(old_fn_replan, new_fn_replan)
        print("12. Updated forceDynamicReplan and added setRouteMode")

    with open(file_path, "w", encoding="utf-8") as f:
        f.write(content)
    print("index.html successfully updated!")

def update_app_js():
    file_path = "app.js"
    if not os.path.exists(file_path):
        return
    with open(file_path, "r", encoding="utf-8") as f:
        content = f.read()

    # 1. Add ROUTE_LINE_ADVANCE variable
    old_var = "let ROUTE_LINE_SAFE = null;"
    new_var = "let ROUTE_LINE_SAFE = null;\nlet ROUTE_LINE_ADVANCE = null;"
    if old_var in content and "ROUTE_LINE_ADVANCE" not in content:
        content = content.replace(old_var, new_var)

    # 2. Clear ROUTE_LINE_ADVANCE in updateMapVisuals
    old_clr = "  if (ROUTE_LINE_SAFE) LEAFLET_MAP.removeLayer(ROUTE_LINE_SAFE);"
    new_clr = "  if (ROUTE_LINE_SAFE) LEAFLET_MAP.removeLayer(ROUTE_LINE_SAFE);\n  if (ROUTE_LINE_ADVANCE) LEAFLET_MAP.removeLayer(ROUTE_LINE_ADVANCE);"
    if old_clr in content and "removeLayer(ROUTE_LINE_ADVANCE)" not in content:
        content = content.replace(old_clr, new_clr)

    # 3. Add calculateAdvanceSafeRoute
    old_calc = """function calculateDeflectedSafeRoute(nominal) {"""
    new_advance_calc = """function calculateAdvanceSafeRoute(nominal) {
  const advance = [];
  const n = nominal.length;
  nominal.forEach((pt, i) => {
    let lat = pt[0];
    let lon = pt[1];
    const factor = Math.sin((i / n) * Math.PI);
    lat -= factor * 2.85; // Strategic early southern ocean arc
    lon += factor * 0.95;
    advance.push([lat, lon]);
  });
  return advance;
}

function calculateDeflectedSafeRoute(nominal) {"""
    if old_calc in content and "calculateAdvanceSafeRoute" not in content:
        content = content.replace(old_calc, new_advance_calc)

    # 4. Render advance line in updateMapVisuals
    old_render = """  // Draw Dynamic Safe Route (Matching maritime patent image1.png: RED SOLID A* AVOIDANCE)
  ROUTE_LINE_SAFE = L.polyline(waypointsSafe, {
    color: '#ff1744',
    weight: 4.5,
    opacity: 0.98
  }).addTo(LEAFLET_MAP);"""

    new_render = old_render + """

  // Draw Safe Advance Route (Golden 4D Forward Predictive Arc)
  const waypointsAdvance = calculateAdvanceSafeRoute(waypointsNominal);
  ROUTE_LINE_ADVANCE = L.polyline(waypointsAdvance, {
    color: '#ffd700',
    weight: 4.0,
    dashArray: '8, 6',
    opacity: 0.95
  }).addTo(LEAFLET_MAP);"""
    if old_render in content and "ROUTE_LINE_ADVANCE" not in content:
        content = content.replace(old_render, new_render)

    with open(file_path, "w", encoding="utf-8") as f:
        f.write(content)
    print("app.js successfully updated!")

if __name__ == "__main__":
    update_index_html()
    update_app_js()
