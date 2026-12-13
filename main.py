#region VEXcode Generated Robot Configuration
from vex import *
import urandom
import math

# Brain should be defined by default
brain=Brain()

# Robot configuration code
left_drive_smart = Motor(Ports.PORT11, GearSetting.RATIO_6_1, True)
right_drive_smart = Motor(Ports.PORT13, GearSetting.RATIO_6_1, False)
drivetrain = DriveTrain(left_drive_smart, right_drive_smart, 319.19, 295, 40, MM, 1)
pivot = Motor55(Ports.PORT12, False)
controller_1 = Controller(PRIMARY)
clawPivot = Motor55(Ports.PORT14, False)
Right_Servo = Servo(brain.three_wire_port.b)
Left_Servo = Servo(brain.three_wire_port.a)


# wait for rotation sensor to fully initialize
wait(30, MSEC)


# Make random actually random
def initializeRandomSeed():
    wait(100, MSEC)
    random = brain.battery.voltage(MV) + brain.battery.current(CurrentUnits.AMP) * 100 + brain.timer.system_high_res()
    urandom.seed(int(random))
      
# Set random seed 
initializeRandomSeed()


def play_vexcode_sound(sound_name):
    # Helper to make playing sounds from the V5 in VEXcode easier and
    # keeps the code cleaner by making it clear what is happening.
    print("VEXPlaySound:" + sound_name)
    wait(5, MSEC)

# add a small delay to make sure we don't print in the middle of the REPL header
wait(200, MSEC)
# clear the console to make sure we don't have the REPL in the console
print("\033[2J")



# define variables used for controlling motors based on controller inputs
drivetrain_l_needs_to_be_stopped_controller_1 = False
drivetrain_r_needs_to_be_stopped_controller_1 = False

# define a task that will handle monitoring inputs from controller_1
def rc_auto_loop_function_controller_1():
    global drivetrain_l_needs_to_be_stopped_controller_1, drivetrain_r_needs_to_be_stopped_controller_1, remote_control_code_enabled
    # process the controller input every 20 milliseconds
    # update the motors based on the input values
    while True:
        if remote_control_code_enabled:
            
            # calculate the drivetrain motor velocities from the controller joystick axies
            # left = axis3 + axis1
            # right = axis3 - axis1
            drivetrain_left_side_speed = controller_1.axis3.position() + controller_1.axis1.position()
            drivetrain_right_side_speed = controller_1.axis3.position() - controller_1.axis1.position()
            
            # check if the value is inside of the deadband range
            if drivetrain_left_side_speed < 5 and drivetrain_left_side_speed > -5:
                # check if the left motor has already been stopped
                if drivetrain_l_needs_to_be_stopped_controller_1:
                    # stop the left drive motor
                    left_drive_smart.stop()
                    # tell the code that the left motor has been stopped
                    drivetrain_l_needs_to_be_stopped_controller_1 = False
            else:
                # reset the toggle so that the deadband code knows to stop the left motor next
                # time the input is in the deadband range
                drivetrain_l_needs_to_be_stopped_controller_1 = True
            # check if the value is inside of the deadband range
            if drivetrain_right_side_speed < 5 and drivetrain_right_side_speed > -5:
                # check if the right motor has already been stopped
                if drivetrain_r_needs_to_be_stopped_controller_1:
                    # stop the right drive motor
                    right_drive_smart.stop()
                    # tell the code that the right motor has been stopped
                    drivetrain_r_needs_to_be_stopped_controller_1 = False
            else:
                # reset the toggle so that the deadband code knows to stop the right motor next
                # time the input is in the deadband range
                drivetrain_r_needs_to_be_stopped_controller_1 = True
            
            # only tell the left drive motor to spin if the values are not in the deadband range
            if drivetrain_l_needs_to_be_stopped_controller_1:
                left_drive_smart.set_velocity(drivetrain_left_side_speed, PERCENT)
                left_drive_smart.spin(FORWARD)
            # only tell the right drive motor to spin if the values are not in the deadband range
            if drivetrain_r_needs_to_be_stopped_controller_1:
                right_drive_smart.set_velocity(drivetrain_right_side_speed, PERCENT)
                right_drive_smart.spin(FORWARD)
        # wait before repeating the process
        wait(20, MSEC)

# define variable for remote controller enable/disable
remote_control_code_enabled = True

rc_auto_loop_thread_controller_1 = Thread(rc_auto_loop_function_controller_1)

#endregion VEXcode Generated Robot Configuration


# --- State Variables & Servo Positions ---
power = 8.0

# Driver match timer state
timer_started = False
timer_start_time = 0.0
screen_lock = False

# Single source of truth for gate states (True = open, False = closed)
left_open = False
right_open = False
gate_busy = False  # Prevents overlapping button presses mid-transition

# Adjust these degree values and delays to match your robot's gates
GATE_NEUTRAL_POS = 0    # Real-world ~45 degrees (gates clear of each other)
leftClosedPos = -45     # Real-world closed (0 position) for left gate
leftOpenPos = 45
rightClosedPos = 45     # Real-world closed (0 position) for right gate
rightOpenPos = -45
GATE_DELAY_MS = 350     # Time for one gate to clear the other during full transitions
FLICK_DELAY_MS = 500    # How long a quick flick holds closed before reopening
# -----------------------------------------


# --- Controller Screen Helpers ---
def draw_controller_line(line_num, text):
    global screen_lock
    while screen_lock:
        wait(10, MSEC)
    screen_lock = True
    try:
        controller_1.screen.clear_line(line_num)
        controller_1.screen.set_cursor(line_num, 1)
        if text:
            controller_1.screen.print(text)
        wait(50, MSEC)  # Respects V5 controller radio screen refresh rate
    finally:
        screen_lock = False


def draw_power_line():
    if power == 8.0:
        draw_controller_line(2, "Power: HIGH (8V)")
    else:
        draw_controller_line(2, "Power: LOW (4V)")


def rumble_controller(pattern):
    global screen_lock
    while screen_lock:
        wait(10, MSEC)
    screen_lock = True
    try:
        controller_1.rumble(pattern)
        wait(50, MSEC)
    finally:
        screen_lock = False


# --- One-Shot Driver Timer & Minute-Color Brain Screen ---
def timer_loop():
    last_second = -1
    final_min_rumbled = False
    blink_on = False

    while True:
        elapsed = int(brain.timer.time(SECONDS) - timer_start_time)
        if elapsed != last_second:
            last_second = elapsed
            minutes = elapsed // 60
            seconds = elapsed % 60
            draw_controller_line(1, "Time: {}:{:02d}".format(minutes, seconds))

            # Select Brain screen blink color based on current match minute
            if elapsed < 60:
                blink_color = Color.GREEN      # Minute 1 (0:00 - 0:59)
            elif elapsed < 120:
                blink_color = Color.BLUE     # Minute 2 (1:00 - 1:59)
            else:
                blink_color = Color.RED        # Minute 3 (2:00+)
                if not final_min_rumbled:
                    final_min_rumbled = True
                    rumble_controller("- -")

            blink_on = not blink_on
            if blink_on:
                brain.screen.clear_screen(blink_color)
            else:
                brain.screen.clear_screen(Color.BLACK)

        wait(100, MSEC)


def start_timer():
    global timer_started, timer_start_time
    # Lock out additional presses once started
    if timer_started:
        return
    timer_started = True
    timer_start_time = brain.timer.time(SECONDS)
    Thread(timer_loop)


# --- Arm Pivot Methods ---
def pivot_up():
    pivot.spin(FORWARD, power, VOLT)

def pivot_down():
    pivot.spin(REVERSE, power, VOLT)

def pivot_stop():
    pivot.stop()


# --- Claw Pivot Methods ---
def pivotClaw_left():
    clawPivot.spin(FORWARD, power, VOLT)

def pivotClaw_right():
    clawPivot.spin(REVERSE, power, VOLT)

def pivotClaw_stop():
    clawPivot.stop()


# --- Core Gate Controller (Left ALWAYS stays on top of Right) ---
def _apply_gate_state(target_left, target_right):
    global left_open, right_open

    if target_left == left_open and target_right == right_open:
        return

    # If the RIGHT gate needs to move, LEFT must be open first so they never collide
    # and so RIGHT always ends up underneath LEFT when closing.
    if target_right != right_open:
        if not left_open:
            Left_Servo.set_position(leftOpenPos, DEGREES)
            left_open = True
            wait(GATE_DELAY_MS, MSEC)

        Right_Servo.set_position(rightOpenPos if target_right else rightClosedPos, DEGREES)
        right_open = target_right

        # If LEFT now needs to close (on top of RIGHT, or while RIGHT is open), wait then close it
        if target_left != left_open:
            wait(GATE_DELAY_MS, MSEC)
            Left_Servo.set_position(leftOpenPos if target_left else leftClosedPos, DEGREES)
            left_open = target_left
    else:
        # Only LEFT is moving; since it is on top, it can move immediately
        Left_Servo.set_position(leftOpenPos if target_left else leftClosedPos, DEGREES)
        left_open = target_left


def set_gates(target_left, target_right):
    global gate_busy
    if gate_busy:
        return
    gate_busy = True
    try:
        _apply_gate_state(target_left, target_right)
    finally:
        gate_busy = False


def init_gates():
    """Startup sequence: neutral 0 deg -> Right closes -> Left closes on top."""
    global left_open, right_open, gate_busy
    gate_busy = True
    try:
        # Both servos go to 0 deg (real-world 45 deg) so they are clear of each other
        Left_Servo.set_position(GATE_NEUTRAL_POS, DEGREES)
        Right_Servo.set_position(GATE_NEUTRAL_POS, DEGREES)
        wait(GATE_DELAY_MS, MSEC)

        # Right closes first (bottom layer)
        Right_Servo.set_position(rightClosedPos, DEGREES)
        wait(GATE_DELAY_MS, MSEC)

        # Left closes second (top layer)
        Left_Servo.set_position(leftClosedPos, DEGREES)
        wait(GATE_DELAY_MS, MSEC)

        left_open = False
        right_open = False
    finally:
        gate_busy = False


# --- Gate Button Actions ---
def move_gate():
    # If either gate is open, close both (Right first, then Left on top).
    # If both are closed, open both (Left first, then Right).
    if left_open or right_open:
        set_gates(False, False)
    else:
        set_gates(True, True)


def toggle_left():
    # Close Left gate (Right open); press again to open both
    if not left_open and right_open:
        set_gates(True, True)
    else:
        set_gates(False, True)


def toggle_right():
    # Close Right gate (Left open); press again to open both
    if left_open and not right_open:
        set_gates(True, True)
    else:
        set_gates(True, False)


def move_gate_left():
    # Flick ONLY Left gate without touching Right or changing gate states
    global gate_busy
    if gate_busy or not left_open:
        return
    gate_busy = True
    try:
        Left_Servo.set_position(leftClosedPos, DEGREES)
        wait(FLICK_DELAY_MS, MSEC)
        Left_Servo.set_position(leftOpenPos, DEGREES)
    finally:
        gate_busy = False


def move_gate_right():
    # Flick ONLY Right gate without touching Left or changing gate states
    global gate_busy
    if gate_busy or not right_open:
        return
    gate_busy = True
    try:
        Right_Servo.set_position(rightClosedPos, DEGREES)
        wait(FLICK_DELAY_MS, MSEC)
        Right_Servo.set_position(rightOpenPos, DEGREES)
    finally:
        gate_busy = False


def toggle_power():
    global power
    if power == 8.0:
        power = 4.0
    else:
        power = 8.0
    draw_power_line()


# --- Register Controller Callbacks ---
def loop():
    # Button Left Bumper | Arm moves down
    controller_1.buttonL1.pressed(pivot_down)
    controller_1.buttonL1.released(pivot_stop)

    # Button Right Bumper | Arm moves up
    controller_1.buttonR1.pressed(pivot_up)
    controller_1.buttonR1.released(pivot_stop)

    # Button Left Trigger | Pivot Claw to Left
    controller_1.buttonL2.pressed(pivotClaw_left)
    controller_1.buttonL2.released(pivotClaw_stop)

    # Button Right Trigger | Pivot Claw to Right
    controller_1.buttonR2.pressed(pivotClaw_right)
    controller_1.buttonR2.released(pivotClaw_stop)

    # Button X | Open/Close Both Gates
    controller_1.buttonX.pressed(move_gate)

    # Button Y | Close Left Gate (Right Open) / Both Open
    controller_1.buttonY.pressed(toggle_left)

    # Button A | Close Right Gate (Left Open) / Both Open
    controller_1.buttonA.pressed(toggle_right)

    # Button Left | Flick Left Gate
    controller_1.buttonLeft.pressed(move_gate_left)

    # Button Right | Flick Right Gate
    controller_1.buttonRight.pressed(move_gate_right)

    # Button B | Toggle Power Controls
    controller_1.buttonB.pressed(toggle_power)

    # Button Up | Start Match Timer (one-shot)
    controller_1.buttonUp.pressed(start_timer)


# --- Startup ---
brain.screen.clear_screen(Color.BLACK)
draw_controller_line(1, "Time: READY")
draw_power_line()
init_gates()
loop()