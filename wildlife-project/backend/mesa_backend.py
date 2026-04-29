"""
Wildlife Conservation MESA System - FINAL VERSION (WITH REAL A* PATHFINDING)
"""

from mesa import Agent
from mesa.model import Model
from mesa.time import RandomActivation
from mesa.space import ContinuousSpace
from flask import Flask, jsonify, request
from flask_cors import CORS
import random
import math
import time
import requests

app = Flask(__name__)
CORS(app)

model = None


# ============================================================
#                  REAL A* PATHFINDING ALGORITHM
# ============================================================

def astar(start, goal, grid_w, grid_h, obstacles=set()):
    """
    A* Pathfinding on grid cells.
    start, goal = (gx, gy)
    obstacles = set of (gx, gy) blocked cells
    Returns: list of grid cells from start → goal
    """
    from heapq import heappush, heappop

    open_list = []
    heappush(open_list, (0, start))
    came_from = {}
    g_score = {start: 0}

    def h(a, b):
        return math.sqrt((a[0]-b[0])**2 + (a[1]-b[1])**2)

    dirs = [(1,0),(-1,0),(0,1),(0,-1)]

    while open_list:
        _, current = heappop(open_list)

        if current == goal:
            # reconstruct path
            path = []
            while current in came_from:
                path.append(current)
                current = came_from[current]
            return path[::-1]  # reverse

        for dx, dy in dirs:
            nx, ny = current[0]+dx, current[1]+dy

            if not (0 <= nx < grid_w and 0 <= ny < grid_h):
                continue
            if (nx, ny) in obstacles:
                continue

            tent_g = g_score[current] + 1

            if (nx, ny) not in g_score or tent_g < g_score[(nx, ny)]:
                came_from[(nx,ny)] = current
                g_score[(nx,ny)] = tent_g
                f = tent_g + h((nx, ny), goal)
                heappush(open_list, (f, (nx, ny)))

    return []


# ============================================================
#                        AGENT CLASSES
# ============================================================

class AnimalAgent(Agent):
    def __init__(self, unique_id, model, species, sci_name, emoji, color, x, y):
        super().__init__(unique_id, model)
        self.species = species
        self.scientific_name = sci_name
        self.emoji = emoji
        self.color = color
        self.x = x
        self.y = y
        self.vx = (random.random() - 0.5) * 3
        self.vy = (random.random() - 0.5) * 3
        self.state = 'roaming'
        self.speed = {'Panthera tigris': 4, 'Elephas maximus': 2, 'Panthera pardus': 3.5,
                      'Axis axis': 3, 'Melursus ursinus': 2.5, 'Bos gaurus': 2,
                      'Cuon alpinus': 3.5, 'Rusa unicolor': 2.8}.get(sci_name, 2.5)

    def step(self):
        # Prey flees from predators
        if self.scientific_name in ['Axis axis', 'Rusa unicolor', 'Bos gaurus']:
            for a in self.model.animals:
                if a.scientific_name in ['Panthera tigris', 'Panthera pardus']:
                    d = math.sqrt((self.x - a.x)**2 + (self.y - a.y)**2)
                    if d < 100 and d > 0:
                        self.state = 'fleeing'
                        self.vx = ((self.x - a.x) / d) * self.speed * 1.5
                        self.vy = ((self.y - a.y) / d) * self.speed * 1.5
                        break
        else:
            self.state = 'roaming'

        # Herding
        if self.scientific_name in ['Axis axis', 'Elephas maximus', 'Bos gaurus']:
            herd = [a for a in self.model.animals if a.scientific_name == self.scientific_name 
                    and a != self and math.sqrt((self.x-a.x)**2+(self.y-a.y)**2) < 80]
            if herd:
                cx = sum(a.x for a in herd) / len(herd)
                cy = sum(a.y for a in herd) / len(herd)
                d = math.sqrt((cx-self.x)**2 + (cy-self.y)**2)
                if d > 5:
                    self.vx += ((cx - self.x) / d) * 0.3
                    self.vy += ((cy - self.y) / d) * 0.3

        self.vx += (random.random() - 0.5) * 0.5
        self.vy += (random.random() - 0.5) * 0.5

        speed = math.sqrt(self.vx**2 + self.vy**2)
        max_spd = self.speed * 1.5 if self.state == 'fleeing' else self.speed
        if speed > max_spd:
            self.vx = (self.vx / speed) * max_spd
            self.vy = (self.vy / speed) * max_spd

        self.x += self.vx
        self.y += self.vy

        if self.x < 30 or self.x > 970: self.vx *= -1
        if self.y < 30 or self.y > 620: self.vy *= -1
        self.x = max(30, min(970, self.x))
        self.y = max(30, min(620, self.y))


class RangerAgent(Agent):
    def __init__(self, unique_id, model, x, y):
        super().__init__(unique_id, model)
        self.x = x
        self.y = y
        self.state = 'patrolling'
        self.path = []
        self.patrol_idx = 0
        self.patrol_pts = [(200, 200), (800, 200), (800, 450), (200, 450)]

    # ======================================================
    #                 NEW A* RESPOND FUNCTION
    # ======================================================
    def respond_to(self, tx, ty):
        self.state = 'responding'
        cell = 25

        # Convert to grid coords
        sx, sy = int(self.x // cell), int(self.y // cell)
        gx, gy = int(tx // cell), int(ty // cell)

        grid_w = 1000 // cell
        grid_h = 650 // cell
        obstacles = set()

        grid_path = astar((sx, sy), (gx, gy), grid_w, grid_h, obstacles)

        # Convert grid path → pixel coords
        self.path = []
        for gx, gy in grid_path:
            px = gx * cell + cell/2
            py = gy * cell + cell/2
            self.path.append((px, py))

    # Movement stays same
    def step(self):
        if self.state == 'responding' and self.path:
            tx, ty = self.path[0]
            d = math.sqrt((self.x - tx)**2 + (self.y - ty)**2)
            if d < 8:
                self.path.pop(0)
                if not self.path:
                    self.state = 'patrolling'
                    for p in self.model.poachers:
                        if not p.captured and math.sqrt((self.x-p.x)**2+(self.y-p.y)**2) < 60:
                            p.captured = True
                            self.model.add_alert('capture', 'Poacher Captured!', 'Forest', '✅', 'success', p.x, p.y)
            else:
                self.x += ((tx - self.x) / d) * 5
                self.y += ((ty - self.y) / d) * 5
        else:
            target = self.patrol_pts[self.patrol_idx]
            d = math.sqrt((self.x - target[0])**2 + (self.y - target[1])**2)
            if d < 10:
                self.patrol_idx = (self.patrol_idx + 1) % 4
            else:
                self.x += ((target[0] - self.x) / d) * 2
                self.y += ((target[1] - self.y) / d) * 2


class PoacherAgent(Agent):
    def __init__(self, unique_id, model, x, y):
        super().__init__(unique_id, model)
        self.x = x
        self.y = y
        self.vx = (random.random() - 0.5) * 2
        self.vy = (random.random() - 0.5) * 2
        self.captured = False

    def step(self):
        if self.captured:
            return
        self.vx += (random.random() - 0.5) * 0.5
        self.vy += (random.random() - 0.5) * 0.5
        speed = math.sqrt(self.vx**2 + self.vy**2)
        if speed > 1.5:
            self.vx = (self.vx / speed) * 1.5
            self.vy = (self.vy / speed) * 1.5
        self.x += self.vx
        self.y += self.vy
        if self.x < 50 or self.x > 950: self.vx *= -1
        if self.y < 50 or self.y > 600: self.vy *= -1
        self.x = max(50, min(950, self.x))
        self.y = max(50, min(600, self.y))


class CameraAgent(Agent):
    def __init__(self, unique_id, model, x, y, cam_type, name):
        super().__init__(unique_id, model)
        self.x = x
        self.y = y
        self.cam_type = cam_type
        self.name = name
        self.radius = 80
        self.last_detect = {}

    def step(self):
        now = time.time()

        if self.cam_type == 'village':
            for a in self.model.animals:
                if a.scientific_name in ['Panthera tigris', 'Panthera pardus', 'Elephas maximus', 'Melursus ursinus']:
                    d = math.sqrt((self.x-a.x)**2 + (self.y-a.y)**2)
                    if d < self.radius:
                        key = f"a-{a.unique_id}"
                        if key not in self.last_detect or now - self.last_detect[key] > 5:
                            self.last_detect[key] = now
                            sev = 'critical' if a.scientific_name == 'Panthera tigris' else 'high'
                            self.model.add_alert('animal', a.species, self.name, a.emoji, sev, a.x, a.y)

        elif self.cam_type == 'forest':
            for p in self.model.poachers:
                if not p.captured:
                    d = math.sqrt((self.x-p.x)**2 + (self.y-p.y)**2)
                    if d < self.radius:
                        key = f"p-{p.unique_id}"
                        if key not in self.last_detect or now - self.last_detect[key] > 8:
                            self.last_detect[key] = now
                            self.model.add_alert('poacher', 'Poacher Detected!', self.name, '🚨', 'critical', p.x, p.y)
                            nearest = min(self.model.rangers, key=lambda r: math.sqrt((r.x-p.x)**2+(r.y-p.y)**2))
                            nearest.respond_to(p.x, p.y)

# creating new class that inherits mesa's model base class
class WildlifeModel(Model):
    def __init__(self, width=1000, height=650):
        super().__init__() # calling parent class model constructor
        self.schedule = RandomActivation(self)
        self.space = ContinuousSpace(width, height, False)
        self.step_count = 0

# creating empty containers on the model to hold data
        self.species_data = {}
        self.animals = []
        self.rangers = []
        self.poachers = []
        self.cameras = []
        self.alerts = []

        self.village_zones = [
            {'x': 80, 'y': 80, 'width': 120, 'height': 90, 'name': 'Village North'},
            {'x': 700, 'y': 500, 'width': 120, 'height': 90, 'name': 'Village South'},
            {'x': 450, 'y': 50, 'width': 100, 'height': 80, 'name': 'Village East'}
        ]
        self.forest_zones = [
            {'x': 350, 'y': 350, 'radius': 100, 'name': 'Deep Forest Central'},
            {'x': 150, 'y': 200, 'radius': 80, 'name': 'Deep Forest West'},
            {'x': 800, 'y': 350, 'radius': 80, 'name': 'Deep Forest East'}
        ]

#counter that gives each agent a unique ID number.
        self._agent_id_counter = 0

# these 4 calls run the helper method 
        self._create_animals()
        self._create_rangers()
        self._create_poachers()
        self._create_cameras()

# Id generator : Every time an agent is created, this function returns a new unique ID.
    def _get_next_id(self):
        self._agent_id_counter += 1
        return self._agent_id_counter

    def fetch_gbif(self, sci_name):
        fallback = {'Panthera tigris': 2500, 'Elephas maximus': 27000, 'Panthera pardus': 12000,
                    'Axis axis': 95000, 'Melursus ursinus': 8500, 'Bos gaurus': 15000,
                    'Cuon alpinus': 5500, 'Rusa unicolor': 42000}
        try:
#Calls the GBIF API to get real sighting counts.
            r = requests.get(f"https://api.gbif.org/v1/occurrence/search?scientificName={sci_name}&country=IN&limit=1", timeout=3)
            if r.status_code == 200:
                return r.json().get('count', fallback.get(sci_name, 10000))
        except:
            pass
        return fallback.get(sci_name, 10000)

    def _create_animals(self):
        species = [
            ('Panthera tigris', 'Bengal Tiger', '🐅', '#FF6B35', 50),
            ('Elephas maximus', 'Asian Elephant', '🐘', '#4A5568', 80),
            ('Panthera pardus', 'Leopard', '🐆', '#D4A574', 60),
            ('Axis axis', 'Chital Deer', '🦌', '#8B4513', 120),
            ('Melursus ursinus', 'Sloth Bear', '🐻', '#2D3748', 40),
            ('Bos gaurus', 'Gaur', '🐃', '#654321', 70),
            ('Cuon alpinus', 'Dhole', '🦊', '#CD7F32', 45),
            ('Rusa unicolor', 'Sambar', '🦌', '#A0522D', 90)
        ]

        print("\n🌍 Fetching GBIF data & creating agents...")
# looping through each species 
        for sci, common, emoji, color, count in species:
            occ = self.fetch_gbif(sci)
            self.species_data[sci] = {'scientificName': sci, 'commonName': common,
                                       'emoji': emoji, 'color': color, 'occurrences': occ}
# Create each animal at a random location inside the world.
            for _ in range(count):
                x, y = random.random() * 900 + 50, random.random() * 550 + 50
                agent = AnimalAgent(self._get_next_id(), self, common, sci, emoji, color, x, y) # Create an animal agent object.
                self.animals.append(agent)# Add to the animal list
                self.schedule.add(agent) # Add to Mesa scheduler so it moves every step
            print(f"  ✅ {common}: {count} agents ({occ:,} GBIF records)")

    def _create_rangers(self):
        print("\n👮 Deploying rangers...")
#Create 3 rangers at fixed patrol positions.
        for x, y in [(150, 100), (850, 100), (500, 550)]:
            r = RangerAgent(self._get_next_id(), self, x, y)
            self.rangers.append(r)
            self.schedule.add(r)
        print(f"  ✅ {len(self.rangers)} rangers with REAL A* pathfinding")

    def _create_poachers(self):
        print("\n⚠️ Creating threats...")
#Create 5 poachers in trouble-prone areas.
        for x, y in [(350, 350), (150, 200), (800, 350), (400, 400), (600, 300)]:
            p = PoacherAgent(self._get_next_id(), self, x, y)
            self.poachers.append(p)
            self.schedule.add(p)
        print(f"  ✅ {len(self.poachers)} poachers")

    def _create_cameras(self):
# Adding village camera and forest camera 
        print("\n📹 Deploying cameras...")
        for x, y, name in [(140, 125, 'Village North'), (760, 545, 'Village South'), (500, 90, 'Village East')]:
            c = CameraAgent(self._get_next_id(), self, x, y, 'village', name)
            self.cameras.append(c)
            self.schedule.add(c)
        for x, y, name in [(350, 350, 'Deep Forest Central'), (150, 200, 'Deep Forest West'), (800, 350, 'Deep Forest East')]:
            c = CameraAgent(self._get_next_id(), self, x, y, 'forest', name)
            self.cameras.append(c)
            self.schedule.add(c)
        print(f"  ✅ {len(self.cameras)} AI cameras\n")

#Used when camera detects animal or poacher.
    def add_alert(self, atype, species, location, emoji, severity, x, y):
        self.alerts.append({
            'id': f"{atype}-{len(self.alerts)}-{time.time()}",
            'type': atype, 'species': species, 'location': location,
            'time': time.strftime('%H:%M:%S'), 'emoji': emoji,
            'severity': severity, 'x': x, 'y': y
        })
        if len(self.alerts) > 50:
            self.alerts.pop(0)

    def step(self):
        self.step_count += 1
        self.schedule.step()


# ============================================================
#                  FLASK API ROUTES
# ============================================================
#Python framework used to create a web server

#Shows a simple message confirming the server is running.
@app.route('/')
def home():
    return jsonify({'status': 'Mesa Wildlife Server Running'})

# Checks username + password from JSON and returns success or error.
@app.route('/api/login', methods=['POST'])
def login():
    data = request.get_json() or {}
    if data.get('username') and data.get('password'):
        return jsonify({'success': True, 'message': f"Welcome {data['username']}!"})
    return jsonify({'success': False, 'message': 'Enter credentials'}), 400

#Creates the entire wildlife simulation model and returns initial data.
@app.route('/api/init', methods=['GET'])
def init():
    global model
    print("\n" + "="*50)
    print("🚀 INITIALIZING MESA MODEL")
    print("="*50)
    model = WildlifeModel()
    return jsonify({
        'status': 'initialized',
        'agent_count': len(model.animals),
        'species_data': model.species_data,
        'cameras': len(model.cameras),
        'rangers': len(model.rangers),
        'poachers': len(model.poachers)
    })

#Moves the simulation forward by one step and returns updated world state.
@app.route('/api/step', methods=['POST'])
def step():
    global model
    if model is None:
        model = WildlifeModel()
    model.step()

    stats = {}
    for a in model.animals:
        stats[a.scientific_name] = stats.get(a.scientific_name, 0) + 1

    return jsonify({
        'agents': [{'id': a.unique_id, 'species': a.species, 'scientificName': a.scientific_name,
                    'x': a.x, 'y': a.y, 'state': a.state} for a in model.animals],
        'rangers': [{'id': r.unique_id, 'x': r.x, 'y': r.y, 'state': r.state, 'path': list(r.path)} for r in model.rangers],
        'poachers': [{'id': p.unique_id, 'x': p.x, 'y': p.y, 'captured': p.captured} for p in model.poachers],
        'cameras': [{'id': c.unique_id, 'x': c.x, 'y': c.y, 'type': c.cam_type, 'name': c.name, 'radius': c.radius} for c in model.cameras],
        'alerts': model.alerts,
        'stats': stats,
        'step': model.step_count,
        'village_zones': model.village_zones,
        'forest_zones': model.forest_zones
    })

#Tells whether the simulation model is initialized or not.
@app.route('/api/status', methods=['GET'])
def status():
    return jsonify({'initialized': model is not None})


if __name__ == '__main__':
    print("\n" + "="*50)
    print("🐅 MESA WILDLIFE AI SYSTEM")
    print("="*50)
    print("✅ Server: http://localhost:5000")
    print("✅ Login: ANY username/password")
    print("="*50 + "\n")
    app.run(host='0.0.0.0', port=5000, debug=False)