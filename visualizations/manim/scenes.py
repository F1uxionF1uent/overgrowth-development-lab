"""White Rim instructional scenes using Manim Community Edition."""
import math

import numpy as np
from manim import (
    Arrow, Axes, Circle, Create, DOWN, Dot, FadeIn, GrowArrow, LEFT, Line,
    NumberPlane, Rectangle, RIGHT, RoundedRectangle, Scene, Text,
    Transform, UP, VGroup, VMobject, Write,
)

BG = "#10171F"
INK = "#E8F1F7"
MUTED = "#8DA3B5"
GRID = "#344858"
CYAN = "#56DDD0"
AMBER = "#F8B96A"
VIOLET = "#9C9BFF"
RED = "#F28983"

class WhiteRim(Scene):
    def heading(self, title, note):
        self.camera.background_color = BG
        name = Text(title, color=INK, font_size=34).to_edge(UP)
        premise = Text(note, color=MUTED, font_size=20).to_edge(DOWN)
        self.play(Write(name), FadeIn(premise), run_time=0.65)

    def pause(self):
        self.wait(1.1)

class VectorDiagram(WhiteRim):
    title = ""
    note = ""
    arrows = ()
    guides = ()
    target = None

    def construct(self):
        self.heading(self.title,self.note)
        plane = NumberPlane(x_range=[-5,5,1],y_range=[-3,3,1],x_length=9,y_length=4.8,
                            background_line_style={"stroke_color":GRID, "stroke_opacity":0.65})
        self.play(Create(plane),run_time=0.55)
        for start,end,label,color in self.arrows:
            arrow = Arrow(plane.c2p(*start),plane.c2p(*end),buff=0,color=color,stroke_width=5)
            text = Text(label,font_size=19,color=color).next_to(plane.c2p(*end),UP,buff=0.08)
            self.play(GrowArrow(arrow),FadeIn(text),run_time=0.45)
        for start,end in self.guides:
            self.play(Create(Line(plane.c2p(*start),plane.c2p(*end),color=MUTED,stroke_width=2)),
                      run_time=0.35)
        if self.target:
            start,end = self.target
            cursor = Dot(plane.c2p(*start),color=AMBER)
            self.add(cursor)
            self.play(cursor.animate.move_to(plane.c2p(*end)),run_time=0.9)
        self.pause()

class DotProduct(VectorDiagram):
    title, note = "Dot product", "Parallel magnitude is the length of the shadow along the axis."
    arrows = (((0,0),(3,2),"a",CYAN),((0,0),(3,0),"projection",AMBER))
    guides = (((3,2),(3,0)),)

class CrossProduct(VectorDiagram):
    title, note = "Cross product", "The parallelogram area is the magnitude; swapping the order reverses the normal."
    arrows = (((0,0),(3,0),"a",CYAN),((0,0),(1,2),"b",AMBER))
    guides = (((1,2),(4,2)),((3,0),(4,2)))

class BasisTransform(VectorDiagram):
    title, note = "Basis transform", "The same local coefficients specify a different point in a new basis."
    arrows = (((0,0),(1,0),"e1",MUTED),((0,0),(0,1),"e2",MUTED),
              ((0,0),(2,0.5),"B1",CYAN),((0,0),(-1,1),"B2",AMBER),
              ((0,0),(3,2),"2B1 + B2",VIOLET))
    guides = (((2,0.5),(1,1.5)),)

class TranslationScale(VectorDiagram):
    title, note = "Scale then translate", "A direction has no translation component; a position does."
    arrows = (((0,0),(1,1),"p",MUTED),((0,0),(2,1),"S p",CYAN),((2,1),(4,2),"offset",AMBER))
    target = ((1,1),(4,2))

class MatrixOrder(VectorDiagram):
    title, note = "Noncommuting transforms", "Moving first and rotating first place the same local point in different locations."
    arrows = (((0,0),(1,0),"p",MUTED),((0,0),(0,1),"R p",CYAN),
              ((0,1),(2,1),"T R p",CYAN),((1,0),(3,0),"T p",AMBER),
              ((0,0),(0,3),"R T p",AMBER))

class VectorProjection(VectorDiagram):
    title, note = "One-axis projection", "The residual is perpendicular even when the axis vector is not unit length."
    arrows = (((0,0),(2,0),"axis",MUTED),((0,0),(3,2),"v",CYAN),((0,0),(3,0),"parallel",AMBER),
              ((3,0),(3,2),"residual",VIOLET))

class PerspectiveDivide(VectorDiagram):
    title, note = "Perspective divide", "Objects at the same horizontal offset subtend a smaller angle farther away."
    arrows = (((0,0),(2,2),"near ray",CYAN),((0,0),(4,2),"far ray",AMBER))
    guides = (((1,-1),(1,2)),((1,1),(2,1)))

class QuaternionArc(WhiteRim):
    def construct(self):
        self.heading("Quaternion half-angle","A 180-degree object rotation spans a 90-degree unit quaternion arc.")
        circle = Circle(radius=2,color=GRID)
        axis = Line(2.35*LEFT,2.35*RIGHT,color=GRID)
        a = Arrow(circle.get_center(),2*RIGHT,buff=0,color=CYAN)
        b = Arrow(circle.get_center(),2*UP,buff=0,color=VIOLET)
        midway = Arrow(circle.get_center(),1.414*(UP+RIGHT),buff=0,color=AMBER)
        self.play(Create(circle),Create(axis),GrowArrow(a))
        self.play(GrowArrow(b),GrowArrow(midway))
        self.pause()

class SlerpShortestPath(WhiteRim):
    def construct(self):
        self.heading("Shortest-arc interpolation","Flip the endpoint sign when the dot is negative. The represented rotation stays the same.")
        circle = Circle(radius=2.1,color=GRID)
        q = Dot(2.1*RIGHT,color=CYAN)
        endpoint = Dot(-1.82*RIGHT+1.05*UP,color=VIOLET)
        self.play(Create(circle),FadeIn(q),FadeIn(endpoint))
        self.play(endpoint.animate.move_to(1.82*RIGHT-1.05*UP))
        self.play(Create(Line(q.get_center(),endpoint.get_center(),color=AMBER)))
        self.pause()

class LinearInterpolation(VectorDiagram):
    title, note = "Lerp along a segment", "The interpolated point moves in proportion to t."
    arrows = (((-3,0),(3,1),"B - A",CYAN),)
    target = ((-3,0),(3,1))

def casteljau(points,t):
    while len(points)>1:
        points = [(a*(1-t)+b*t) for a,b in zip(points,points[1:])]
    return points[0]

class CubicBezier(WhiteRim):
    def construct(self):
        self.heading("Cubic Bezier","Interpolate the control polygon three times to find a point on the curve.")
        points = [np.array(p,dtype=float) for p in ((-4,-1,0),(-3,2,0),(1,-2,0),(4,1,0))]
        poly = VGroup(*(Line(a,b,color=GRID) for a,b in zip(points,points[1:])))
        handles = VGroup(*(Dot(p,color=CYAN) for p in points))
        curve = VMobject(color=AMBER).set_points_as_corners([casteljau(points,i/80) for i in range(81)])
        self.play(Create(poly),FadeIn(handles))
        marker = Dot(casteljau(points,0),color=VIOLET)
        self.add(marker)
        self.play(Create(curve),marker.animate.move_to(casteljau(points,0.5)),run_time=1.7)
        mids = [0.5*(a+b) for a,b in zip(points,points[1:])]
        segments = VGroup(*(Line(a,b,color=CYAN) for a,b in zip(mids,mids[1:])))
        self.play(Create(segments))
        self.pause()

class SplineJoin(VectorDiagram):
    title, note = "Spline C1 join", "The two emphasized handles share a direction and equal derivative magnitude."
    arrows = (((-1,-1),(0,0),"incoming",CYAN),((0,0),(1,1),"outgoing",AMBER))
    guides = (((-4,-2),(-1,-1)),((1,1),(4,1)))

class TimePlot(WhiteRim):
    title = ""
    note = ""
    x_limit = 5
    y_low = 0
    y_high = 5
    traces = ()
    threshold = None

    def construct(self):
        self.heading(self.title,self.note)
        axes = Axes(x_range=(0,self.x_limit,self.x_limit/5),
                    y_range=(self.y_low,self.y_high,(self.y_high-self.y_low)/5),x_length=8.6,y_length=4.5,
                    axis_config={"color":MUTED,"include_tip":False})
        self.play(Create(axes),run_time=0.55)
        if self.threshold is not None:
            self.play(Create(Line(axes.c2p(0,self.threshold),axes.c2p(self.x_limit,self.threshold),
                                  color=RED,stroke_width=2)),run_time=0.4)
        for color,points in self.traces:
            curve = VMobject(color=color,stroke_width=4)
            curve.set_points_as_corners([axes.c2p(x,y) for x,y in points])
            self.play(Create(curve),run_time=1.0)
        self.pause()

class BallisticTrajectory(TimePlot):
    title, note, x_limit, y_high = "Ballistic arc","Horizontal velocity stays fixed; vertical velocity changes.", 2, 6
    traces = ((CYAN,[(i/30,10*(i/30)-5*(i/30)**2) for i in range(61)]),)

class VelocityDerivative(TimePlot):
    title, note, x_limit, y_low, y_high = "Velocity is a derivative","The vertical velocity crosses zero at the height maximum.", 2,-10,10
    traces = ((AMBER,[(0,10),(2,-10)]),)

class EulerComparison(TimePlot):
    title, note, x_limit, y_high = "Euler integration","The exact solution lies between explicit and semi-implicit estimates in this case.",1,1.7
    traces = ((INK,[(i/40,(i/40)**2) for i in range(41)]),
              (CYAN,[(0,0),(.5,0),(1,.5)]),(AMBER,[(0,0),(.5,.5),(1,1.5)]))

class FixedStepAccumulator(TimePlot):
    title, note, x_limit, y_high = "Fixed-step accumulator","A render frame can consume several equal simulation ticks.",3,40
    threshold = 10
    traces = ((VIOLET,[(0,0),(1,7),(1.9,30),(2,0),(2.9,35),(3,5)]),)

class SlabIntersection(VectorDiagram):
    title, note = "Slab intersection", "The segment crosses the box only when the axis intervals overlap."
    arrows = (((-4,0),(4,0),"delta",CYAN),)
    guides = (((-1,-1),(-1,1)),((-1,1),(2,1)),((2,1),(2,-1)),((2,-1),(-1,-1)))
    target = ((-4,0),(-1,0))

class SweptCollision(VectorDiagram):
    title, note = "Tunneling and sweep", "Both sampled endpoints miss. The swept segment finds the first contact."
    arrows = (((-4,-1),(4,-1),"one tick",AMBER),)
    guides = (((0,-2),(0,1)),((0.5,-2),(.5,1)))
    target = ((-4,-1),(0,-1))

class ContactImpulse(VectorDiagram):
    title, note = "Contact impulse", "Opposite impulses change individual velocities while total momentum is conserved."
    arrows = (((-1,0),(-4,0),"-J",CYAN),((1,0),(4,0),"+J",AMBER))

class DistanceConstraint(VectorDiagram):
    title, note = "Distance constraint", "Anchor A is fixed. An inverse-mass correction moves B onto the rest length."
    arrows = (((-3,0),(3,0),"too long",MUTED),((3,0),(1,0),"correction",AMBER))
    target = ((3,0),(1,0))

class TwoLinkIK(VectorDiagram):
    title, note = "Two-link inverse kinematics", "The two-link construction has alternative bends for a reachable endpoint."
    arrows = (((-2,0),(-.2,2.4),"upper",CYAN),((-.2,2.4),(3,0),"lower",AMBER))
    guides = (((-2,0),(-.2,-2.4)),((-.2,-2.4),(3,0)))

class FOVCone(VectorDiagram):
    title, note = "Field of view", "Use half the field-of-view angle for the dot-product threshold."
    arrows = (((-3,0),(0,0),"forward",CYAN),((-3,0),(1,2),"target",AMBER))
    guides = (((-3,0),(2,2.5)),((-3,0),(2,-2.5)))

class RayOcclusion(VectorDiagram):
    title, note = "Occlusion ray", "An obstacle before the endpoint blocks line of sight."
    arrows = (((-4,0),(4,0),"target ray",CYAN),)
    guides = (((0,-1),(0,1)),((0,1),(1,1)),((1,1),(1,-1)),((1,-1),(0,-1)))
    target = ((-4,0),(0,0))

class AStarFrontier(WhiteRim):
    def construct(self):
        self.heading("A* around a wall","Order the frontier by path cost plus its remaining lower bound.")
        grid = VGroup()
        cells = {}
        for x in range(5):
            for y in range(3):
                marker = Rectangle(width=.9,height=.9,stroke_color=GRID,fill_opacity=.07,fill_color=INK)
                marker.move_to((x-2)*RIGHT+(y-1)*UP)
                cells[(x,y)] = marker
                grid.add(marker)
        self.play(Create(grid))
        self.play(cells[(2,1)].animate.set_fill(RED,.7))
        route = [(0,1),(1,1),(1,0),(2,0),(3,0),(3,1),(4,1)]
        for i,key in enumerate(route):
            self.play(cells[key].animate.set_fill(AMBER if i in (0,6) else CYAN,.67),run_time=.24)
        self.pause()

class ArrivalSteering(TimePlot):
    title, note, x_limit, y_high = "Arrive steering","Desired speed falls as distance falls below the slow radius.",5,5
    traces = ((CYAN,[(0,0),(2,4),(5,4)]),)

class GateStateMachine(WhiteRim):
    def construct(self):
        self.heading("Two-gate state machine","Only the expected gate advances the drill. Leaving the rim produces Lost.")
        labels = ("Ready","Gate A","Gate B","Won")
        nodes = []
        for i,label in enumerate(labels):
            card = RoundedRectangle(width=2,height=.78,corner_radius=.12,stroke_color=CYAN)
            card.move_to((-3.75+2.5*i)*RIGHT)
            nodes.append(VGroup(card,Text(label,font_size=23,color=INK).move_to(card)))
        lost = RoundedRectangle(width=2,height=.78,corner_radius=.12,stroke_color=RED).shift(1.55*DOWN)
        lost_text = Text("Lost",font_size=23,color=INK).move_to(lost)
        for node in nodes:
            self.play(FadeIn(node),run_time=.25)
        self.play(FadeIn(lost),FadeIn(lost_text))
        for a,b in zip(nodes,nodes[1:]):
            self.play(GrowArrow(Arrow(a.get_right(),b.get_left(),buff=.06,color=AMBER)),run_time=.35)
        self.play(GrowArrow(Arrow(nodes[1].get_bottom(),lost.get_top(),buff=.08,color=RED)),
                  GrowArrow(Arrow(nodes[2].get_bottom(),lost.get_top(),buff=.08,color=RED)))
        self.pause()

class AttackFrameData(WhiteRim):
    def construct(self):
        self.heading("Attack frame windows","Active includes its first tick and excludes recovery's first tick.")
        lengths = (4,2,6)
        names = ("Startup","Active","Recovery")
        start = -4.5
        for n,name,color in zip(lengths,names,(VIOLET,AMBER,CYAN),strict=True):
            width = .75*n
            bar = Rectangle(width=width,height=.85,color=color,fill_color=color,fill_opacity=.22)
            bar.move_to((start+width/2)*RIGHT)
            text = Text(f"{name} · {n}",font_size=20,color=INK).move_to(bar)
            self.play(Create(bar),FadeIn(text))
            start += width
        self.pause()

class PoseBlend(VectorDiagram):
    title, note = "Pose masks", "The torso follows the overlay while the zero-weight lower body keeps its base pose."
    arrows = (((0,0),(0,2),"base torso",MUTED),((0,0),(2,1),"overlay",VIOLET),
              ((0,0),(1,1.5),"blended torso",CYAN),((0,0),(-1,-2),"base leg preserved",AMBER))

class FrustumCulling(VectorDiagram):
    title, note = "Conservative culling", "Discard shapes completely outside a plane; retain any intersecting bound."
    arrows = (((-3,0),(0,0),"view",MUTED),)
    guides = (((-2,0),(3,2)),((-2,0),(3,-2)),((3,-2),(3,2)))
    target = ((2,0),(1,2))

class FogFalloff(TimePlot):
    title, note, x_limit, y_high = "Atmospheric transmittance","Equal increments of distance multiply transmission by a constant.", 30, 1
    threshold = .5
    traces = ((CYAN,[(i/3,math.exp(-math.log(2)*i/30)) for i in range(91)]),)

class LODThresholds(TimePlot):
    title, note, x_limit, y_high = "LOD hysteresis","A buffer between the two distance thresholds reduces switching.",8,45
    threshold = 12
    traces = ((VIOLET,[(i,d) for i,d in enumerate([5,11,13,9,7,42,29,27,10])]),)

class FrameBudget(TimePlot):
    title, note, x_limit, y_high = "Frame-time budget","A short spike can fail the tail budget even when the median looks stable.",7,24
    threshold = 16.67
    traces = ((AMBER,[(i,t) for i,t in enumerate([12,13,16,18,11,11,14,12])]),)
