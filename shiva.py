import turtle
import re
import os

class GCodeVisualizer:
    def __init__(self):
        self.screen = turtle.Screen()
        self.screen.setup(1000, 800)
        self.screen.title("GCode Visualizer")
        self.screen.bgcolor("#f0f0f0")
        
        self.turtle = turtle.Turtle()
        self.turtle.speed(0)
        self.turtle.hideturtle()
        
        # Setup UI elements
        self.setup_ui()
        
    def setup_ui(self):
        # Create a status turtle
        self.status_turtle = turtle.Turtle()
        self.status_turtle.hideturtle()
        self.status_turtle.penup()
        self.status_turtle.goto(0, -self.screen.window_height()/2 + 30)
        
    def parse_gcode(self, filename):
        commands = []
        line_number = 0
        
        # Check if file exists
        if not os.path.exists(filename):
            print(f"Error: File '{filename}' not found in current directory: {os.getcwd()}")
            return []
            
        try:
            with open(filename, "r") as file:
                for line in file:
                    line_number += 1
                    line = line.strip()
                    if not line or line.startswith(';'):  # Skip empty lines and comments
                        continue
                    
                    # Check if it's a G0 or G1 command
                    if line.startswith('G0') or line.startswith('G1'):
                        cmd = line.split()[0]  # Get the full command (might be G0, G00, G1, G01)
                        x = y = None
                        
                        # Extract coordinates using regex to handle different formats
                        x_match = re.search(r'X([-\d.]+)', line)
                        y_match = re.search(r'Y([-\d.]+)', line)
                        
                        if x_match:
                            x = float(x_match.group(1))
                        if y_match:
                            y = float(y_match.group(1))
                        
                        # Only add commands that have coordinates
                        if x is not None or y is not None:
                            commands.append((cmd, x, y))
        except Exception as e:
            print(f"Error parsing G-code at line {line_number}: {e}")
            return []
            
        return commands
    
    def calculate_scale(self, commands):
        # Find min and max coordinates to determine scaling
        x_coords = [cmd[1] for cmd in commands if cmd[1] is not None]
        y_coords = [cmd[2] for cmd in commands if cmd[2] is not None]
        
        if not x_coords or not y_coords:
            return 1, 0, 0  # No scaling needed
        
        min_x, max_x = min(x_coords), max(x_coords)
        min_y, max_y = min(y_coords), max(y_coords)
        
        # Calculate center offset
        center_x = (min_x + max_x) / 2
        center_y = (min_y + max_y) / 2
        
        # Calculate scale factor to fit the drawing
        width = max_x - min_x
        height = max_y - min_y
        
        if width == 0 or height == 0:
            return 1, center_x, center_y
            
        scale_x = (self.screen.window_width() * 0.8) / width
        scale_y = (self.screen.window_height() * 0.8) / height
        scale = min(scale_x, scale_y)
        
        return scale, center_x, center_y
    
    def draw_with_turtle(self, commands):
        self.turtle.clear()
        self.turtle.penup()
        
        # Calculate scaling and centering
        scale, center_x, center_y = self.calculate_scale(commands)
        
        # Update status
        self.update_status(f"Rendering {len(commands)} commands...")
        
        # Draw the G-code
        travel_lines = 0
        draw_lines = 0
        
        # Start position
        first_point = True
        
        for i, (cmd, x, y) in enumerate(commands):
            if x is not None and y is not None:
                # Apply scaling and centering
                scaled_x = (x - center_x) * scale
                scaled_y = (y - center_y) * scale
                
                if cmd in ['G0', 'G00']:  # Move without drawing
                    self.turtle.penup()
                    self.turtle.goto(scaled_x, scaled_y)
                    travel_lines += 1
                elif cmd in ['G1', 'G01']:  # Draw line
                    # If this is the first point, move to it without drawing
                    if first_point:
                        self.turtle.penup()
                        self.turtle.goto(scaled_x, scaled_y)
                        self.turtle.pendown()
                        first_point = False
                    else:
                        self.turtle.pendown()
                        self.turtle.goto(scaled_x, scaled_y)
                    draw_lines += 1
            
            # Update progress periodically
            if i % 10 == 0:
                self.update_status(f"Rendering: {i}/{len(commands)} commands")
                self.screen.update()
        
        # Final status update
        self.update_status(f"Complete: {draw_lines} drawn lines, {travel_lines} travel moves")
        
    def update_status(self, message):
        self.status_turtle.clear()
        self.status_turtle.write(message, align="center", font=("Arial", 14, "normal"))
        
    def main(self):
        # Use a simple filename without the full path first for testing
        filename = "shiva_gcode.txt"
        
        # Parse G-code
        self.update_status("Parsing G-code file...")
        self.screen.update()
        
        commands = self.parse_gcode(filename)
        print(f"Found {len(commands)} commands")  # Debug output
        
        if not commands:
            self.update_status("No valid G-code commands found or file error")
            # Keep window open
            self.screen.exitonclick()
            return
            
        # Draw the G-code
        self.draw_with_turtle(commands)
        
        # Finish up
        self.turtle.hideturtle()
        self.screen.update()
        
        # Keep window open until clicked
        self.screen.exitonclick()

# Create and run the visualizer
if __name__ == "__main__":
    visualizer = GCodeVisualizer()
    visualizer.main()