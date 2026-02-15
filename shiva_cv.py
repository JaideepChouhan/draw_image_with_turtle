import turtle
import cv2

# Load image in grayscale
img = cv2.imread("shiva_3.png", 0)

# Invert colors if needed (so silhouette = white, background = black)
img = cv2.bitwise_not(img)

# Threshold to get binary image
_, thresh = cv2.threshold(img, 127, 255, cv2.THRESH_BINARY)

# Find contours
contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

# Select the largest contour (silhouette, not box)
contour = max(contours, key=cv2.contourArea)

# Setup Turtle screen
screen = turtle.Screen()
screen.setup(1000, 800)
screen.bgcolor("white")

t = turtle.Turtle()
t.speed(0)
t.fillcolor("black")

# Scale factor to fit
scale = 0.5

# Move to first point
first_point = contour[0][0]
t.penup()
t.goto(first_point[0] * scale - 300, -first_point[1] * scale + 300)

# Start filling silhouette
t.begin_fill()
t.pendown()

for point in contour:
    x, y = point[0]
    t.goto(x * scale - 300, -y * scale + 300)

# Close the path
t.goto(first_point[0] * scale - 300, -first_point[1] * scale + 300)
t.end_fill()

t.hideturtle()
screen.exitonclick()
