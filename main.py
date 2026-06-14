# pyrefly: ignore [missing-import]
import pygame
import math
import sys
import random
import os

pygame.init()


SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600
TILE_SIZE = 40
FPS = 60


COLOR_KEY = (255, 0, 255)
ORANGE_ROBOT = (243, 115, 56)
CYAN_VISOR = (0, 255, 255)
WHEEL_DARK = (30, 30, 30)
STEEL_GREY = (160, 160, 160)
STONE_DARK = (100, 105, 95)
STONE_LIGHT = (140, 145, 135)
GRASS_GREEN = (46, 125, 50)
CART_BROWN = (101, 67, 33)
SPIKE_GREY = (80, 85, 90)
SPIKE_RED = (220, 60, 60)
GOLD_BORDER = (218, 165, 32)
GOLD_GLOW = (255, 223, 0)
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)


screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
pygame.display.set_caption("Journey to the Temple")
clock = pygame.time.Clock()


pygame.mixer.init()
try:

    pygame.mixer.music.load("sfx/music.wav")
    pygame.mixer.music.set_volume(0.3)
    pygame.mixer.music.play(-1)
    

    ambience_sound = pygame.mixer.Sound("sfx/ambience.wav")
    ambience_sound.set_volume(0.2)
    ambience_channel = pygame.mixer.Channel(1)
    ambience_channel.play(ambience_sound, loops=-1)

    jump_sfx = pygame.mixer.Sound("sfx/jump.wav")
    jump_sfx.set_volume(0.4)
    fail_sfx = pygame.mixer.Sound("sfx/hit.wav")
    fail_sfx.set_volume(0.5)
except pygame.error as e:
    print(f"BGM/SFX warning: {e} (Continuing with silent placeholders)")
    jump_sfx = None
    fail_sfx = None

grass_tiles = []
for i in range(9):
    path = f"Image/tiles/grass/{i}.png"
    try:
        surf = pygame.image.load(path).convert_alpha()
        surf_scaled = pygame.transform.scale(surf, (TILE_SIZE, TILE_SIZE))
        grass_tiles.append(surf_scaled)
    except Exception as e:
        print(f"Error loading tile {path}: {e}")
        grass_tiles.append(None)


decor_tiles = []
for i in range(4):
    path = f"Image/tiles/decor/{i}.png"
    try:
        surf = pygame.image.load(path).convert_alpha()
        surf_scaled = pygame.transform.scale(surf, (TILE_SIZE, TILE_SIZE))
        decor_tiles.append(surf_scaled)
    except Exception as e:
        print(f"Error loading decor {path}: {e}")

large_decor_tiles = []
for i in range(3):
    path = f"Image/tiles/large_decor/{i}.png"
    try:
        surf = pygame.image.load(path).convert_alpha()
        surf_scaled = pygame.transform.scale(surf, (TILE_SIZE * 2, TILE_SIZE * 2))
        large_decor_tiles.append(surf_scaled)
    except Exception as e:
        print(f"Error loading large decor {path}: {e}")


portal_img = None
try:
    portal_img = pygame.image.load("Image/tiles/gate/portal.png").convert_alpha()
    portal_img = pygame.transform.scale(portal_img, (293, 160))
except Exception as e:
    print(f"Error loading portal image: {e}")
class Camera:
    def __init__(self, width, height):
        self.camera_rect = pygame.Rect(0, 0, width, height)
        self.width = width
        self.height = height

    def update(self, target_rect, level_width, level_height):
        x = target_rect.centerx - int(self.width / 2)
        y = target_rect.centery - int(self.height / 2)
        x = max(0, min(x, level_width - self.width))
        y = max(0, min(y, level_height - self.height))

        self.camera_rect.x = x
        self.camera_rect.y = y

    def apply(self, entity_rect):
        """Translate an entity's rect to screen coordinates for rendering."""
        return entity_rect.move(-self.camera_rect.x, -self.camera_rect.y)

    def apply_pos(self, x, y):
        """Translate simple coordinates to screen coordinates."""
        return x - self.camera_rect.x, y - self.camera_rect.y
class LevelBackground:
    """Manages the background image for the current level with clamped parallax scrolling."""
    def __init__(self, level_idx, screen_w, screen_h):
        self.screen_w = screen_w
        self.screen_h = screen_h
        self.level_idx = level_idx
        self.bg_surf = None
        self.bg_width = screen_w
        
        path = f"Image/background/{level_idx + 1}.png"
        try:
            raw_img = pygame.image.load(path).convert()
            img_w, img_h = raw_img.get_size()
            aspect = img_w / img_h
            self.bg_width = int(screen_h * aspect)
            self.bg_surf = pygame.transform.scale(raw_img, (self.bg_width, screen_h))
        except Exception as e:
            print(f"Error loading background {path}: {e}")
            self.bg_surf = pygame.Surface((screen_w, screen_h))
            self.bg_surf.fill((40, 20, 60))

    def draw(self, dest_surf, camera_x, level_width):
        if not self.bg_surf:
            return
            
        max_cam_x = max(1, level_width - self.screen_w)
        max_bg_x = max(0, self.bg_width - self.screen_w)
        
        ratio = max_bg_x / max_cam_x
        offset_x = -int(camera_x * ratio)
        
        offset_x = max(-max_bg_x, min(0, offset_x))
        dest_surf.blit(self.bg_surf, (offset_x, 0))


class ParticleSystem:
    """Creates floating particles for gold sparkles at the Goal and dust clouds at the wheel."""
    def __init__(self):
        self.particles = []

    def add_particle(self, x, y, vx, vy, color, size, lifetime):
        self.particles.append({
            'x': x,
            'y': y,
            'vx': vx,
            'vy': vy,
            'color': color,
            'size': size,
            'lifetime': lifetime,
            'max_lifetime': lifetime
        })

    def update(self):
        for p in self.particles[:]:
            p['x'] += p['vx']
            p['y'] += p['vy']
            p['lifetime'] -= 1
            if p['lifetime'] <= 0:
                self.particles.remove(p)

    def draw(self, dest_surf, camera):
        for p in self.particles:
            screen_x, screen_y = camera.apply_pos(p['x'], p['y'])
            alpha = int(255 * (p['lifetime'] / p['max_lifetime']))
            p_surf = pygame.Surface((p['size'] * 2, p['size'] * 2), pygame.SRCALPHA)
            pygame.draw.circle(p_surf, (*p['color'], alpha), (p['size'], p['size']), p['size'])
            dest_surf.blit(p_surf, (screen_x - p['size'], screen_y - p['size']))


class Player:

    def __init__(self, x, y):

        self.width = 29
        self.height = 69
        self.rect = pygame.Rect(x, y, self.width, self.height)


        self.x_speed = 0.0
        self.y_speed = 0.0
        self.move_speed = 5.5
        self.acceleration = 0.4
        self.deceleration = 0.25
        self.gravity = 0.6
        self.jump_power = -11.5
        self.max_fall_speed = 12.0
        self.on_ground = False


        self.wheel_radius = 14
        self.angle = 0.0 
        self.facing = 1 

        try:
            self.body_img = pygame.image.load("Image/Character/ROBOTbody.png").convert_alpha()
            self.wheel_img = pygame.image.load("Image/Character/ROBOTwheel.png").convert_alpha()

            body_w, body_h = self.body_img.get_size()
            wheel_w, wheel_h = self.wheel_img.get_size()
            self.width = max(body_w, wheel_w)
            self.wheel_radius = wheel_h // 2

            self.height = body_h + (self.wheel_radius * 2) - 2
            self.rect.width = self.width
            self.rect.height = self.height
        except Exception as e:
            print(f"Error loading character sprite: {e}. Fallback to procedural placeholders.")

            self.body_img = self._create_body_surface()
            self.wheel_img = self._create_wheel_surface()
            self.width = 36
            self.height = 56
            self.rect.width = 36
            self.rect.height = 56
            self.wheel_radius = 16

    def _create_body_surface(self):

        surf = pygame.Surface((36, 38), pygame.SRCALPHA)

        pygame.draw.rect(surf, ORANGE_ROBOT, (0, 6, 36, 32), border_radius=8)

        pygame.draw.rect(surf, (40, 40, 40), (4, 12, 28, 8), border_radius=3)

        pygame.draw.rect(surf, CYAN_VISOR, (6, 14, 24, 4), border_radius=2)

        pygame.draw.line(surf, STEEL_GREY, (18, 6), (18, 0), 2)
        pygame.draw.circle(surf, ORANGE_ROBOT, (18, 0), 2)
        return surf

    def _create_wheel_surface(self):

        size = self.wheel_radius * 2
        surf = pygame.Surface((size, size), pygame.SRCALPHA)

        pygame.draw.circle(surf, WHEEL_DARK, (self.wheel_radius, self.wheel_radius), self.wheel_radius)

        pygame.draw.circle(surf, STEEL_GREY, (self.wheel_radius, self.wheel_radius), self.wheel_radius - 2, 2)

        pygame.draw.circle(surf, (80, 80, 80), (self.wheel_radius, self.wheel_radius), 4)

        for angle_deg in [0, 45, 90, 135]:
            rad = math.radians(angle_deg)
            dx = math.cos(rad) * (self.wheel_radius - 2)
            dy = math.sin(rad) * (self.wheel_radius - 2)
            pygame.draw.line(surf, STEEL_GREY, 
                             (self.wheel_radius - dx, self.wheel_radius - dy), 
                             (self.wheel_radius + dx, self.wheel_radius + dy), 2)
        return surf

    def handle_input(self, keys):

        target_speed = 0
        if keys[pygame.K_a]:
            target_speed = -self.move_speed
            self.facing = -1
        if keys[pygame.K_d]:
            target_speed = self.move_speed
            self.facing = 1


        if target_speed != 0:

            self.x_speed += (target_speed - self.x_speed) * self.acceleration
        else:

            self.x_speed += (0 - self.x_speed) * self.deceleration


        if keys[pygame.K_SPACE] and self.on_ground:
            self.y_speed = self.jump_power
            self.on_ground = False
            if jump_sfx:
                jump_sfx.play()

    def update(self, platforms, spikes, particles):

        self.y_speed += self.gravity
        if self.y_speed > self.max_fall_speed:
            self.y_speed = self.max_fall_speed


        self.rect.x += int(self.x_speed)
        

        for plat in platforms:
            if self.rect.colliderect(plat):
                if self.x_speed > 0:
                    self.rect.right = plat.left
                elif self.x_speed < 0:
                    self.rect.left = plat.right
                self.x_speed = 0.0


        self.rect.y += int(self.y_speed)
        self.on_ground = False
        

        for plat in platforms:
            if self.rect.colliderect(plat):
                if self.y_speed > 0:
                    self.rect.bottom = plat.top
                    self.y_speed = 0.0
                    self.on_ground = True
                elif self.y_speed < 0:
                    self.rect.top = plat.bottom
                    self.y_speed = 0.0

        if abs(self.x_speed) > 0.1:
            dx = self.x_speed
            delta_angle = (dx / self.wheel_radius) * (180.0 / math.pi)
            self.angle -= delta_angle 


        if self.on_ground and abs(self.x_speed) > 1.5:
            if random.random() < 0.25:

                dust_x = self.rect.centerx - int(self.facing * 10)
                dust_y = self.rect.bottom - 4
                vx = -self.facing * random.uniform(0.5, 1.5)
                vy = -random.uniform(0.2, 1.0)
                particles.add_particle(dust_x, dust_y, vx, vy, (140, 120, 100), random.randint(2, 5), random.randint(15, 30))

    def draw(self, dest_surf, camera):
        wheel_center_x = self.rect.centerx
        wheel_center_y = self.rect.bottom - self.wheel_radius
        

        rotated_wheel = pygame.transform.rotate(self.wheel_img, self.angle)
        wheel_draw_rect = rotated_wheel.get_rect(center=(wheel_center_x, wheel_center_y))
        screen_wheel_rect = camera.apply(wheel_draw_rect)
        

        body_draw_x = self.rect.x
        body_draw_y = self.rect.y
        
        body_render = self.body_img
        if self.facing == -1:
            body_render = pygame.transform.flip(self.body_img, True, False)
            
        screen_body_rect = camera.apply(pygame.Rect(body_draw_x, body_draw_y, self.rect.width, self.rect.height - self.wheel_radius * 2))

        dest_surf.blit(body_render, screen_body_rect.topleft)
        dest_surf.blit(rotated_wheel, screen_wheel_rect.topleft)


class HiddenTrap:

    def __init__(self, x, y, is_crumbling=False):
        self.rect = pygame.Rect(x, y, TILE_SIZE, TILE_SIZE)

        self.spike_rect = pygame.Rect(x, y + 15, TILE_SIZE, TILE_SIZE - 15)
        self.revealed = False
        self.is_crumbling = is_crumbling
        self.crumble_timer = 25 
        self.active_crumble = False


class MovingPlatform:

    def __init__(self, x, y, vertical=False):
        self.rect = pygame.Rect(x, y, TILE_SIZE, TILE_SIZE)
        self.start_x = x
        self.start_y = y
        self.active = False
        self.speed = 1.8
        self.direction = 1  
        self.distance_traveled = 0.0
        self.max_distance = 160.0 
        self.vertical = vertical


def load_level_from_file(level_idx):
    """Loads a level layout from levels/level_{idx + 1}.py."""
    import importlib
    import sys
    module_name = f"levels.level_{level_idx + 1}"
    try:
        if module_name in sys.modules:
            module = importlib.reload(sys.modules[module_name])
        else:
            module = importlib.import_module(module_name)
        return module.MAP_DATA
    except Exception as e:
        print(f"Error loading level module {module_name}: {e}")

        return [
            "................................................................................",
            "................................................................................",
            "................................................................................",
            "................................................................................",
            "................................................................................",
            "................................................................................",
            "................................................................................",
            "................................................................................",
            "................................................................................",
            "................................................................................",
            "................................................................................",
            "P...................................................................G...........",
            "XXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX",
            "XXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX",
            "XXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX"
        ]


class DecorObject:

    def __init__(self, image, x, y, is_large=False):
        self.image = image
        self.is_large = is_large
        if is_large:
            self.rect = pygame.Rect(x, y, TILE_SIZE * 2, TILE_SIZE * 2)
        else:
            self.rect = pygame.Rect(x, y, TILE_SIZE, TILE_SIZE)

    def draw(self, dest_surf, camera):
        screen_rect = camera.apply(self.rect)
        dest_surf.blit(self.image, screen_rect.topleft)


class Level:

    def __init__(self, map_data):
        self.map_data = map_data
        self.platforms = []
        self.spikes = []
        self.broken_carts = []
        self.hidden_traps = []
        self.moving_platforms = []
        self.decors = []
        self.goal_rect = None
        self.player_start_pos = (100, 400)
        

        self.height_tiles = len(map_data)
        self.width_tiles = len(map_data[0]) if self.height_tiles > 0 else 0
        self.width_px = self.width_tiles * TILE_SIZE
        self.height_px = self.height_tiles * TILE_SIZE

        self._parse_level()

    def get_tile_image(self, grid_x, grid_y):

        def has_solid(gx, gy):
            if gy < 0 or gy >= self.height_tiles or gx < 0 or gx >= self.width_tiles:
                return False
            if gx >= len(self.map_data[gy]):
                return False
            char = self.map_data[gy][gx]
            return char in ['X', 'C', 'H']

        top = has_solid(grid_x, grid_y - 1)
        bottom = has_solid(grid_x, grid_y + 1)
        left = has_solid(grid_x - 1, grid_y)
        right = has_solid(grid_x + 1, grid_y)

        if not top:
            if not left and right:
                return 0  
            elif left and not right:
                return 2  
            else:
                return 1  
        elif top and bottom:
            if not left and right:
                return 3  
            elif left and not right:
                return 5 
            else:
                return 4  
        else:
            if not left and right:
                return 6  
            elif left and not right:
                return 8  
            else:
                return 7  

    def _parse_level(self):
        for r_idx, row in enumerate(self.map_data):
            for c_idx, char in enumerate(row):
                x = c_idx * TILE_SIZE
                y = r_idx * TILE_SIZE
                
                if char == 'P':

                    self.player_start_pos = (x, y)
                elif char == 'X':

                    rect = pygame.Rect(x, y, TILE_SIZE, TILE_SIZE)
                    self.platforms.append(rect)
                elif char == 'C':

                    rect = pygame.Rect(x, y, TILE_SIZE, TILE_SIZE)
                    self.platforms.append(rect)
                    self.broken_carts.append(rect)
                elif char == 'H':

                    is_crumbling = (r_idx >= 12)
                    trap = HiddenTrap(x, y, is_crumbling=is_crumbling)
                    self.hidden_traps.append(trap)
                    self.platforms.append(trap.rect)
                elif char == 'M':

                    plat = MovingPlatform(x, y, vertical=False)
                    self.moving_platforms.append(plat)
                    self.platforms.append(plat.rect)
                elif char == 'V':

                    plat = MovingPlatform(x, y, vertical=True)
                    self.moving_platforms.append(plat)
                    self.platforms.append(plat.rect)
                elif char == 'S':

                    rect = pygame.Rect(x, y + 15, TILE_SIZE, TILE_SIZE - 15) 
                    self.spikes.append(rect)
                elif char == 'G':

                    self.goal_rect = pygame.Rect(x, y - TILE_SIZE, TILE_SIZE * 2, TILE_SIZE * 2)


        import random
        lvl_rng = random.Random(sum(ord(c) for c in "".join(self.map_data)))
        placed_positions = set()
        for gx in range(self.width_tiles):
            for gy in range(1, self.height_tiles):
                if (gx, gy - 1) in placed_positions:
                    continue
                if gx >= len(self.map_data[gy]) or gx >= len(self.map_data[gy - 1]):
                    continue
                char = self.map_data[gy][gx]
                if char in ['X', 'C', 'H']:
                    above_char = self.map_data[gy - 1][gx]
                    if above_char == '.':
                        px_x = gx * TILE_SIZE
                        px_y = (gy - 1) * TILE_SIZE
                        
                        dist_to_spawn = math.hypot(px_x - self.player_start_pos[0], px_y - self.player_start_pos[1])
                        if dist_to_spawn < 80:
                            continue
                            
                        if self.goal_rect and self.goal_rect.collidepoint(px_x, px_y):
                            continue
                            
                        occupied = False
                        test_rect = pygame.Rect(px_x, px_y, TILE_SIZE, TILE_SIZE)
                        for spk in self.spikes:
                            if test_rect.colliderect(spk):
                                occupied = True
                                break
                        if occupied:
                            continue
                            
                        roll = lvl_rng.random()
                        if roll < 0.12: 
                            if decor_tiles:
                                img = lvl_rng.choice(decor_tiles)
                                if img:
                                    self.decors.append(DecorObject(img, px_x, px_y, is_large=False))
                                    placed_positions.add((gx, gy - 1))
                        elif roll < 0.18: 
                            if gx + 1 < self.width_tiles and gy - 2 >= 0:
                                area_clear = True
                                for tx in [gx, gx + 1]:
                                    for ty in [gy - 1, gy - 2]:
                                        if self.map_data[ty][tx] != '.' or (tx, ty) in placed_positions:
                                            area_clear = False
                                        if math.hypot(tx * TILE_SIZE - self.player_start_pos[0], ty * TILE_SIZE - self.player_start_pos[1]) < 80:
                                            area_clear = False
                                if area_clear and large_decor_tiles:
                                    img = lvl_rng.choice(large_decor_tiles)
                                    if img:
                                        self.decors.append(DecorObject(img, gx * TILE_SIZE, (gy - 2) * TILE_SIZE, is_large=True))
                                        for tx in [gx, gx + 1]:
                                            for ty in [gy - 1, gy - 2]:
                                                placed_positions.add((tx, ty))

    def update(self, player, particles):
        player_rect = player.rect
        for trap in self.hidden_traps:
            if not trap.revealed:

                dist = math.hypot(player_rect.centerx - trap.rect.centerx, player_rect.centery - trap.rect.centery)
                if dist <= 90:
                    if trap.is_crumbling:
                        trap.active_crumble = True
                        trap.revealed = True
                    else:
                        trap.revealed = True
 
                        if trap.rect in self.platforms:
                            self.platforms.remove(trap.rect)

                        self.spikes.append(trap.spike_rect)
    
                        for _ in range(8):
                            particles.add_particle(
                                trap.rect.centerx + random.randint(-10, 10),
                                trap.rect.top + random.randint(-5, 5),
                                random.uniform(-1.5, 1.5),
                                -random.uniform(1.0, 3.0),
                                (120, 125, 115),  
                                random.randint(2, 5),
                                random.randint(15, 30)
                            )
            elif trap.is_crumbling and trap.active_crumble:
                trap.crumble_timer -= 1
            
                if random.random() < 0.3:
                    particles.add_particle(
                        trap.rect.centerx + random.randint(-15, 15),
                        trap.rect.top,
                        random.uniform(-0.5, 0.5),
                        random.uniform(0.5, 1.5),
                        (100, 105, 95),
                        random.randint(1, 3),
                        random.randint(10, 20)
                    )
                if trap.crumble_timer <= 0:
                    trap.active_crumble = False
                   
                    if trap.rect in self.platforms:
                        self.platforms.remove(trap.rect)
                  
                    x_val = trap.rect.x
                    y_val = trap.rect.y
                    self.platforms = [p for p in self.platforms if not (p.x == x_val and p.y >= y_val)]
         
                    for _ in range(15):
                        particles.add_particle(
                            trap.rect.centerx + random.randint(-15, 15),
                            trap.rect.centery + random.randint(-15, 15),
                            random.uniform(-2.0, 2.0),
                            random.uniform(-1.0, 2.5),
                            (100, 105, 95),
                            random.randint(2, 6),
                            random.randint(25, 50)
                        )

  
        for plat in self.moving_platforms:
            if plat.active:
                if plat.vertical:
                    dy = plat.speed * plat.direction
                    plat.rect.y += int(dy)
                    plat.distance_traveled += abs(dy)
                    
                  
                    if (player.on_ground and 
                        abs(player_rect.bottom - plat.rect.top) <= 5 and 
                        player_rect.right > plat.rect.left + 2 and 
                        player_rect.left < plat.rect.right - 2):
                        player_rect.y += int(dy)
                        player.y_speed = 0.0 
                        
                    if plat.distance_traveled >= plat.max_distance:
                        plat.direction *= -1
                        plat.distance_traveled = 0.0
                else:
                    dx = plat.speed * plat.direction
                    plat.rect.x += int(dx)
                    plat.distance_traveled += abs(dx)
                    
                
                    if (player.on_ground and 
                        abs(player_rect.bottom - plat.rect.top) <= 4 and 
                        player_rect.right > plat.rect.left + 2 and 
                        player_rect.left < plat.rect.right - 2):
                        player_rect.x += int(dx)
                        
                    if plat.distance_traveled >= plat.max_distance:
                        plat.direction *= -1
                        plat.distance_traveled = 0.0
            else:
             
                if (player.on_ground and 
                    abs(player_rect.bottom - plat.rect.top) <= 5 and 
                    player_rect.right > plat.rect.left + 2 and 
                    player_rect.left < plat.rect.right - 2):
                    plat.active = True

    def draw(self, dest_surf, camera):
     
        for plat in self.platforms:
            if plat in self.broken_carts or plat in [m.rect for m in self.moving_platforms]:
                continue
            
            grid_x = plat.x // TILE_SIZE
            grid_y = plat.y // TILE_SIZE
            
          
            offset_x, offset_y = 0, 0
            for trap in self.hidden_traps:
                if trap.is_crumbling and trap.active_crumble and trap.rect == plat:
                    offset_x = random.randint(-2, 2)
                    offset_y = random.randint(-2, 2)
                    break

            tile_idx = self.get_tile_image(grid_x, grid_y)
            tile_img = grass_tiles[tile_idx] if tile_idx < len(grass_tiles) else None
            
            screen_rect = camera.apply(plat)
            draw_pos = (screen_rect.x + offset_x, screen_rect.y + offset_y)
            if tile_img:
                dest_surf.blit(tile_img, draw_pos)
            else:
               
                shake_rect = screen_rect.move(offset_x, offset_y)
                pygame.draw.rect(dest_surf, STONE_DARK, shake_rect)
                pygame.draw.rect(dest_surf, STONE_LIGHT, shake_rect, 2)
                if grid_y > 0 and self.map_data[grid_y - 1][grid_x] not in ['X', 'C']:
                    grass_rect = pygame.Rect(shake_rect.x, shake_rect.y, TILE_SIZE, 6)
                    pygame.draw.rect(dest_surf, GRASS_GREEN, grass_rect)

       
        for plat in self.moving_platforms:
            screen_rect = camera.apply(plat.rect)
         
            pygame.draw.rect(dest_surf, GOLD_BORDER, screen_rect, border_radius=4)
            pygame.draw.rect(dest_surf, (80, 50, 20), (screen_rect.x + 2, screen_rect.y + 2, TILE_SIZE - 4, TILE_SIZE - 4), border_radius=2)
 
            if plat.vertical:
                pygame.draw.line(dest_surf, GOLD_GLOW, (screen_rect.centerx, screen_rect.top + 5), (screen_rect.centerx, screen_rect.bottom - 5), 2)
                pygame.draw.polygon(dest_surf, GOLD_GLOW, [(screen_rect.centerx - 4, screen_rect.top + 8), (screen_rect.centerx, screen_rect.top + 2), (screen_rect.centerx + 4, screen_rect.top + 8)])
                pygame.draw.polygon(dest_surf, GOLD_GLOW, [(screen_rect.centerx - 4, screen_rect.bottom - 8), (screen_rect.centerx, screen_rect.bottom - 2), (screen_rect.centerx + 4, screen_rect.bottom - 8)])
            else:
                pygame.draw.line(dest_surf, GOLD_GLOW, (screen_rect.left + 5, screen_rect.centery), (screen_rect.right - 5, screen_rect.centery), 2)
                pygame.draw.polygon(dest_surf, GOLD_GLOW, [(screen_rect.left + 8, screen_rect.centery - 4), (screen_rect.left + 2, screen_rect.centery), (screen_rect.left + 8, screen_rect.centery + 4)])
                pygame.draw.polygon(dest_surf, GOLD_GLOW, [(screen_rect.right - 8, screen_rect.centery - 4), (screen_rect.right - 2, screen_rect.centery), (screen_rect.right - 8, screen_rect.centery + 4)])

    
        for dec in self.decors:
            dec.draw(dest_surf, camera)


        for cart in self.broken_carts:
            screen_rect = camera.apply(cart)
         
            pygame.draw.rect(dest_surf, CART_BROWN, (screen_rect.x + 2, screen_rect.y + 10, TILE_SIZE - 4, 15), border_radius=2)
   
            pygame.draw.line(dest_surf, STEEL_GREY, (screen_rect.centerx - 12, screen_rect.bottom - 10), (screen_rect.centerx + 12, screen_rect.bottom - 10), 3)
        
            pygame.draw.circle(dest_surf, (50, 30, 20), (screen_rect.centerx - 8, screen_rect.bottom - 10), 8, 2)
            pygame.draw.circle(dest_surf, (50, 30, 20), (screen_rect.centerx + 8, screen_rect.bottom - 14), 8, 2)


        for spike in self.spikes:
        
            screen_rect = camera.apply(spike)
           
            triangle_w = TILE_SIZE // 3
            for i in range(3):
                tx_left = screen_rect.x + i * triangle_w
                tx_right = tx_left + triangle_w
                tx_center = tx_left + (triangle_w // 2)
                ty_bottom = screen_rect.bottom
                ty_top = screen_rect.y - 10  

            
                pygame.draw.polygon(dest_surf, SPIKE_GREY, [(tx_left, ty_bottom), (tx_center, ty_top), (tx_right, ty_bottom)])
                pygame.draw.polygon(dest_surf, SPIKE_RED, [(tx_center - 2, ty_top + 6), (tx_center, ty_top), (tx_center + 2, ty_top + 6)])


        if self.goal_rect:
            screen_goal = camera.apply(self.goal_rect)
            
            if portal_img:
                p_width = portal_img.get_width()
                p_height = portal_img.get_height()
                
               
                portal_x = screen_goal.centerx - p_width // 2
                portal_y = screen_goal.bottom - p_height
                
                dest_surf.blit(portal_img, (portal_x, portal_y))
                
             
                ticks = pygame.time.get_ticks()
                pulse = math.sin(ticks * 0.007) * 4
                swirl_cx = screen_goal.centerx
                swirl_cy = screen_goal.bottom - 62
                
                for r in [22, 15, 8]:
                    color = GOLD_GLOW if r % 2 == 0 else CYAN_VISOR
                    curr_r = max(2, r + int(pulse * (r / 22.0)))
                    surf_circle = pygame.Surface((curr_r * 2, curr_r * 2), pygame.SRCALPHA)
          
                    pygame.draw.circle(surf_circle, color + (90,), (curr_r, curr_r), curr_r)
                    dest_surf.blit(surf_circle, (swirl_cx - curr_r, swirl_cy - curr_r))
            else:
    
                ticks = pygame.time.get_ticks()
                pulse = math.sin(ticks * 0.007) * 4
                pygame.draw.rect(dest_surf, (15, 10, 30), (screen_goal.x + 24, screen_goal.y + 20, screen_goal.width - 48, 60))
                portal_cx = screen_goal.x + 40
                portal_cy = screen_goal.y + 50
                for r in [20, 14, 8]:
                    color = GOLD_GLOW if r % 2 == 0 else CYAN_VISOR
                    curr_r = max(2, r + int(pulse * (r / 20.0)))
                    pygame.draw.circle(dest_surf, color, (portal_cx, portal_cy), curr_r)
                pygame.draw.polygon(dest_surf, GOLD_BORDER, [
                    (screen_goal.x + 6, screen_goal.y + 20),
                    (screen_goal.centerx, screen_goal.y - 15),
                    (screen_goal.right - 6, screen_goal.y + 20)
                ])
                pygame.draw.polygon(dest_surf, GOLD_GLOW, [
                    (screen_goal.x + 16, screen_goal.y + 16),
                    (screen_goal.centerx, screen_goal.y - 4),
                    (screen_goal.right - 16, screen_goal.y + 16)
                ])



LEVEL_TITLES = [
    "1. Angkor Path",
    "2. Tonle Sap Crossing",
    "3. Kampong Thom Carts",
    "4. Mekong Rapids",
    "5. Battambang Ruins",
    "6. Cardamom Climb",
    "7. Kep Cliffs",
    "8. Banteay Srei Maze",
    "9. Preah Vihear Ascent",
    "10. The Temple Sanctuary"
]


class Game:

    def __init__(self):
        self.state = "MENU"  
        self.current_level_idx = 0
        self.death_count = 0
        self.transition_timer = 0
        
   
        self.select_row = 0
        self.select_col = 0
        self.menu_choice = 0
        
  
        self.bg = None
        self.camera = Camera(SCREEN_WIDTH, SCREEN_HEIGHT)
        self.particles = ParticleSystem()
        self.load_level(self.current_level_idx)

     
        self.font_title = pygame.font.SysFont("impact", 56)
        self.font_subtitle = pygame.font.SysFont("arial", 24)
        self.font_ui = pygame.font.SysFont("arial", 18)

    def load_level(self, idx):
        self.current_level_idx = idx
        self.level = Level(load_level_from_file(self.current_level_idx))
        self.player = Player(*self.level.player_start_pos)
        self.particles.particles.clear()
        self.bg = LevelBackground(idx, SCREEN_WIDTH, SCREEN_HEIGHT)

    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            
            if event.type == pygame.KEYDOWN:
                if self.state == "MENU":
                    if event.key in [pygame.K_UP, pygame.K_w]:
                        self.menu_choice = (self.menu_choice - 1) % 2
                    elif event.key in [pygame.K_DOWN, pygame.K_s]:
                        self.menu_choice = (self.menu_choice + 1) % 2
                    elif event.key in [pygame.K_RETURN, pygame.K_SPACE]:
                        if self.menu_choice == 0:
                            self.state = "PLAYING"
                            self.death_count = 0
                            self.load_level(0)
                        else:
                            self.state = "LEVEL_SELECT"
                            self.select_row = 0
                            self.select_col = 0
                
                elif self.state == "LEVEL_SELECT":
                    if event.key in [pygame.K_LEFT, pygame.K_a]:
                        self.select_col = (self.select_col - 1) % 5
                    elif event.key in [pygame.K_RIGHT, pygame.K_d]:
                        self.select_col = (self.select_col + 1) % 5
                    elif event.key in [pygame.K_UP, pygame.K_w]:
                        self.select_row = (self.select_row - 1) % 2
                    elif event.key in [pygame.K_DOWN, pygame.K_s]:
                        self.select_row = (self.select_row + 1) % 2
                    elif event.key in [pygame.K_RETURN, pygame.K_SPACE]:
                        selected_idx = self.select_row * 5 + self.select_col
                        self.state = "PLAYING"
                        self.death_count = 0
                        self.load_level(selected_idx)
                    elif event.key == pygame.K_ESCAPE:
                        self.state = "MENU"
                
                elif self.state == "PLAYING":
                    if event.key == pygame.K_ESCAPE:
                        self.state = "MENU"
                
                elif self.state == "GAME_OVER":
                    if event.key == pygame.K_r:
                        self.state = "PLAYING"
                        self.load_level(self.current_level_idx)
                
                elif self.state == "VICTORY":
                    if event.key in [pygame.K_RETURN, pygame.K_SPACE, pygame.K_r]:
                        self.state = "MENU"

    def update(self):
       
        self.particles.update()

        if self.state == "PLAYING":
            keys = pygame.key.get_pressed()
            self.player.handle_input(keys)
            self.level.update(self.player, self.particles)
            self.player.update(self.level.platforms, self.level.spikes, self.particles)

         
            self.camera.update(self.player.rect, self.level.width_px, self.level.height_px)

          
            if self.player.rect.top > SCREEN_HEIGHT:
                self.handle_death()

      
            for spike in self.level.spikes:
                if self.player.rect.colliderect(spike):
                    self.handle_death()
                    break

        
            if self.level.goal_rect and self.player.rect.colliderect(self.level.goal_rect):
 
                if self.current_level_idx + 1 < len(LEVEL_TITLES):
                    self.state = "LEVEL_TRANSITION"
                    self.transition_timer = 90
                else:
                    self.state = "VICTORY"

          
            if self.level.goal_rect:
                if random.random() < 0.15:
                    gx = random.randint(self.level.goal_rect.left, self.level.goal_rect.right)
                    gy = random.randint(self.level.goal_rect.top, self.level.goal_rect.bottom)
                    self.particles.add_particle(gx, gy, random.uniform(-0.5, 0.5), -random.uniform(1.0, 2.5), (255, 215, 0), random.randint(2, 5), random.randint(30, 60))

        elif self.state == "LEVEL_TRANSITION":
           
            self.transition_timer -= 1
            if self.transition_timer <= 0:
                self.load_level(self.current_level_idx + 1)
                self.state = "PLAYING"

    def handle_death(self):
        self.death_count += 1
        if fail_sfx:
            fail_sfx.play()
        self.state = "GAME_OVER"

    def draw(self):
      
        if self.bg:
            self.bg.draw(screen, self.camera.camera_rect.x, self.level.width_px)

        if self.state in ["PLAYING", "LEVEL_TRANSITION", "GAME_OVER"]:
         
            self.level.draw(screen, self.camera)
            self.player.draw(screen, self.camera)
            self.particles.draw(screen, self.camera)

   
            title_text = self.font_ui.render(f"Level: {LEVEL_TITLES[self.current_level_idx]}", True, WHITE)
            screen.blit(title_text, (20, 20))
   
            deaths_text = self.font_ui.render(f"Deaths: {self.death_count}", True, WHITE)
            screen.blit(deaths_text, (SCREEN_WIDTH - 120, 20))

 
        if self.state == "MENU":
            
            menu_overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
            menu_overlay.fill((15, 10, 25, 120))  
            screen.blit(menu_overlay, (0, 0))

            title_shadow = self.font_title.render("JOURNEY TO THE TEMPLE", True, BLACK)
            title_render = self.font_title.render("JOURNEY TO THE TEMPLE", True, GOLD_GLOW)
            screen.blit(title_shadow, (SCREEN_WIDTH // 2 - title_shadow.get_width() // 2 + 3, 153))
            screen.blit(title_render, (SCREEN_WIDTH // 2 - title_render.get_width() // 2, 150))

            sub_render = self.font_subtitle.render("A Cambodian Cultural Rolling", True, (240, 240, 240))
            screen.blit(sub_render, (SCREEN_WIDTH // 2 - sub_render.get_width() // 2, 230))

       
            if self.player:
          
                scale_factor = 2.0
                body_w = int(self.player.body_img.get_width() * scale_factor)
                body_h = int(self.player.body_img.get_height() * scale_factor)
                wheel_w = int(self.player.wheel_img.get_width() * scale_factor)
                wheel_h = int(self.player.wheel_img.get_height() * scale_factor)

              
                scaled_wheel = pygame.transform.scale(self.player.wheel_img, (wheel_w, wheel_h))
             
                menu_angle = (pygame.time.get_ticks() // 15) % 360
                rotated_wheel = pygame.transform.rotate(scaled_wheel, menu_angle)
                wheel_rect = rotated_wheel.get_rect(center=(SCREEN_WIDTH // 2, 370))
                
         
                suspension_bounce = math.sin(pygame.time.get_ticks() * 0.005) * 4
                scaled_body = pygame.transform.scale(self.player.body_img, (body_w, body_h))
            
                body_bottom = 370 - (wheel_h // 2) + int(5 * scale_factor) + int(suspension_bounce)
                body_rect = scaled_body.get_rect(centerx=SCREEN_WIDTH // 2, bottom=body_bottom)
                
                screen.blit(scaled_body, body_rect.topleft)
                screen.blit(rotated_wheel, wheel_rect.topleft)
            else:
            
                pygame.draw.rect(screen, ORANGE_ROBOT, (SCREEN_WIDTH // 2 - 30, 300, 60, 60), border_radius=12)
                pygame.draw.circle(screen, WHEEL_DARK, (SCREEN_WIDTH // 2, 380), 24)

      
            start_btn_color = GOLD_GLOW if self.menu_choice == 0 else WHITE
            select_btn_color = GOLD_GLOW if self.menu_choice == 1 else WHITE
            
            start_text = self.font_subtitle.render("ADVENTURE START", True, start_btn_color)
            select_text = self.font_subtitle.render("SELECT STAGE", True, select_btn_color)
            
            start_x = SCREEN_WIDTH // 2 - start_text.get_width() // 2
            start_y = 440
            select_x = SCREEN_WIDTH // 2 - select_text.get_width() // 2
            select_y = 490
            
          
            if self.menu_choice == 0:
                pygame.draw.rect(screen, GOLD_BORDER, (start_x - 25, start_y - 8, start_text.get_width() + 50, 38), 2, border_radius=6)
            else:
                pygame.draw.rect(screen, GOLD_BORDER, (select_x - 25, select_y - 8, select_text.get_width() + 50, 38), 2, border_radius=6)
                
            screen.blit(start_text, (start_x, start_y))
            screen.blit(select_text, (select_x, select_y))

        elif self.state == "LEVEL_SELECT":
      
            select_overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
            select_overlay.fill((15, 10, 25, 200))
            screen.blit(select_overlay, (0, 0))

        
            title_shadow = self.font_title.render("SELECT A SACRED STAGE", True, BLACK)
            title_render = self.font_title.render("SELECT A SACRED STAGE", True, GOLD_GLOW)
            screen.blit(title_shadow, (SCREEN_WIDTH // 2 - title_shadow.get_width() // 2 + 2, 62))
            screen.blit(title_render, (SCREEN_WIDTH // 2 - title_render.get_width() // 2, 60))

          
            card_w, card_h = 130, 90
            start_x = 50
            spacing_x = 140
            start_y = 180
            spacing_y = 130

            for r in range(2):
                for c in range(5):
                    idx = r * 5 + c
                    x = start_x + c * spacing_x
                    y = start_y + r * spacing_y
                    
                    is_hovered = (r == self.select_row and c == self.select_col)
                    
                    
                    card_rect = pygame.Rect(x, y, card_w, card_h)
                    card_bg = (30, 25, 45) if not is_hovered else (50, 40, 75)
                    pygame.draw.rect(screen, card_bg, card_rect, border_radius=8)
                    
                  
                    border_color = GOLD_GLOW if is_hovered else STEEL_GREY
                    border_width = 3 if is_hovered else 1
                    pygame.draw.rect(screen, border_color, card_rect, border_width, border_radius=8)
                    
                  
                    num_text = self.font_subtitle.render(f"Level {idx + 1}", True, WHITE)
                    screen.blit(num_text, (x + card_w // 2 - num_text.get_width() // 2, y + 15))
                    
                
                    name_parts = LEVEL_TITLES[idx].split(". ", 1)
                    lvl_name = name_parts[1] if len(name_parts) > 1 else name_parts[0]
                
                    if len(lvl_name) > 12:
                        lvl_name = lvl_name[:10] + ".."
                    name_text = self.font_ui.render(lvl_name, True, (200, 200, 200) if not is_hovered else GOLD_GLOW)
                    screen.blit(name_text, (x + card_w // 2 - name_text.get_width() // 2, y + 50))

  
            inst_text = self.font_subtitle.render("Press ENTER to Roll | Press ESC to Go Back", True, WHITE)
            screen.blit(inst_text, (SCREEN_WIDTH // 2 - inst_text.get_width() // 2, 480))

        elif self.state == "LEVEL_TRANSITION":
      
            fade_surf = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
      
            if self.transition_timer > 45:
          
                alpha = int(255 * ((90 - self.transition_timer) / 45))
            else:
          
                alpha = int(255 * (self.transition_timer / 45))
            fade_surf.fill((10, 5, 20, alpha))
            screen.blit(fade_surf, (0, 0))

           
            lbl = self.font_title.render("LEVEL CLEAR!", True, GOLD_GLOW)
            screen.blit(lbl, (SCREEN_WIDTH // 2 - lbl.get_width() // 2, SCREEN_HEIGHT // 2 - 40))

        elif self.state == "GAME_OVER":
          
            dead_overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
            dead_overlay.fill((120, 10, 10, 80))
            screen.blit(dead_overlay, (0, 0))

            label = self.font_title.render("SYSTEM FAILURE", True, (255, 60, 60))
            screen.blit(label, (SCREEN_WIDTH // 2 - label.get_width() // 2, SCREEN_HEIGHT // 2 - 60))

            inst = self.font_subtitle.render("Press R to Reboot & Respawn", True, WHITE)
            screen.blit(inst, (SCREEN_WIDTH // 2 - inst.get_width() // 2, SCREEN_HEIGHT // 2 + 10))

        elif self.state == "VICTORY":
            victory_overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
            victory_overlay.fill((15, 30, 20, 200))  
            screen.blit(victory_overlay, (0, 0))

            title = self.font_title.render("SACRED SANCTUARY REACHED", True, GOLD_GLOW)
            screen.blit(title, (SCREEN_WIDTH // 2 - title.get_width() // 2, 180))

            msg1 = self.font_subtitle.render("PL-2 has arrived at the Heart of the Angkor Temple Complex!", True, WHITE)
            msg2 = self.font_subtitle.render(f"Journey completed with {self.death_count} reboot cycles.", True, (200, 255, 200))
            screen.blit(msg1, (SCREEN_WIDTH // 2 - msg1.get_width() // 2, 280))
            screen.blit(msg2, (SCREEN_WIDTH // 2 - msg2.get_width() // 2, 320))

            restart_msg = self.font_subtitle.render("Press R or ENTER to return to Main Menu", True, (220, 220, 220))
            screen.blit(restart_msg, (SCREEN_WIDTH // 2 - restart_msg.get_width() // 2, 450))

        pygame.display.flip()


def main():
    game = Game()
    while True:
        game.handle_events()
        game.update()
        game.draw()
        clock.tick(FPS)


if __name__ == "__main__":
    main()
