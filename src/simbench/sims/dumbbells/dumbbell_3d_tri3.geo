//==============================================================================
// Gmsh 3D cylindrical dumbbell tensile specimen (tet4 / tet10 -> tri3 / tri6)
//==============================================================================
SetFactory("OpenCASCADE");

General.Terminal = 1;

//_* MOOSEHERDER VARIABLES - START
file_name = "dumbbell_3d_tri3.msh";

// Geometric variables (mm)
outer_diam = 20.0;
gauge_diam = 10.0;
gauge_len = 50.0;
shoulder_rad = 10.0;
total_len = 90.0;

// Mesh variables
elem_order = 1;
mesh_ref = 1;
mesh_size = 6.0 / mesh_ref;
num_threads = 4;
//** MOOSEHERDER VARIABLES - END

//------------------------------------------------------------------------------
// Derived geometry
r_out = outer_diam / 2.0;
r_gauge = gauge_diam / 2.0;
dr = r_out - r_gauge;
dy_sh = Sqrt(shoulder_rad * shoulder_rad - (shoulder_rad - dr) * (shoulder_rad - dr));

y0 = 0.0;
y2 = (total_len - gauge_len) / 2.0;
y1 = y2 - dy_sh;
y3 = y2 + gauge_len;
y4 = y3 + dy_sh;
y5 = total_len;

tol = 0.1;

//------------------------------------------------------------------------------
// 2D axisymmetric half-profile in XY plane (x >= 0, z = 0)
p0 = newp; Point(p0) = {0.0, y0, 0.0};
p1 = newp; Point(p1) = {r_out, y0, 0.0};
p2 = newp; Point(p2) = {r_out, y1, 0.0};
p3 = newp; Point(p3) = {r_gauge, y2, 0.0};
p4 = newp; Point(p4) = {r_gauge, y3, 0.0};
p5 = newp; Point(p5) = {r_out, y4, 0.0};
p6 = newp; Point(p6) = {r_out, y5, 0.0};
p7 = newp; Point(p7) = {0.0, y5, 0.0};

// Shoulder fillet arcs (OpenCASCADE Circle: xc, yc, zc, r, a1, a2)
ang_sh = Asin(dy_sh / shoulder_rad);
xc_sh = r_gauge + shoulder_rad;

l0 = newl; Line(l0) = {p0, p1};
l1 = newl; Line(l1) = {p1, p2};
c1 = newl; Circle(c1) = {xc_sh, y2, 0.0, shoulder_rad, Pi, Pi + ang_sh};
l2 = newl; Line(l2) = {p3, p4};
c2 = newl; Circle(c2) = {xc_sh, y3, 0.0, shoulder_rad, Pi - ang_sh, Pi};
l3 = newl; Line(l3) = {p5, p6};
l4 = newl; Line(l4) = {p6, p7};
l5 = newl; Line(l5) = {p7, p0};

cl = newll; Curve Loop(cl) = {l0, l1, -c1, l2, -c2, l3, l4, l5};
s_prof = news; Plane Surface(s_prof) = {cl};

// Revolve 360 deg around Y axis
Extrude { {0, 1, 0}, {0, 0, 0}, 2*Pi } { Surface{s_prof}; }

//------------------------------------------------------------------------------
// Mesh sizing
MeshSize{ PointsOf{ Volume{:}; } } = mesh_size;

//------------------------------------------------------------------------------
// Physical volumes and surfaces
Physical Volume("dumbbell-vol") = {Volume{:}};

s_bot() = Surface In BoundingBox{
    -r_out - tol, y0 - tol, -r_out - tol,
     r_out + tol, y0 + tol,  r_out + tol
};
Physical Surface("bc-base-disp") = {s_bot()};

s_top() = Surface In BoundingBox{
    -r_out - tol, y5 - tol, -r_out - tol,
     r_out + tol, y5 + tol,  r_out + tol
};
Physical Surface("bc-top-disp") = {s_top()};

//------------------------------------------------------------------------------
// Global meshing
Mesh.Algorithm = 6;
Mesh.Algorithm3D = 10;

General.NumThreads = num_threads;
Mesh.MaxNumThreads1D = num_threads;
Mesh.MaxNumThreads2D = num_threads;
Mesh.MaxNumThreads3D = num_threads;

Mesh.ElementOrder = elem_order;
Mesh.SecondOrderLinear = 0;
Mesh.SecondOrderIncomplete = 0;
Mesh.HighOrderOptimize = 2;
Mesh 3;

Save Str(file_name);
