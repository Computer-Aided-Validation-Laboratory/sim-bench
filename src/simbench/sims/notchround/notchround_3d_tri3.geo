//==============================================================================
// Gmsh 3D notched round bar specimen (tet4 / tet10 -> tri3 / tri6)
//==============================================================================
SetFactory("OpenCASCADE");

General.Terminal = 1;

//_* MOOSEHERDER VARIABLES - START
file_name = "notchround_3d_tri3.msh";

// Geometric variables (mm)
outer_diam = 20.0;
neck_diam = 10.0;
notch_rad = 10.0;
total_len = 40.0;

// Mesh variables
elem_order = 1;
mesh_ref = 1;
mesh_size = 5.0 / mesh_ref;
num_threads = 4;
//** MOOSEHERDER VARIABLES - END

//------------------------------------------------------------------------------
// Derived geometry
r_out = outer_diam / 2.0;
r_neck = neck_diam / 2.0;
dr = r_out - r_neck;
dy_sh = Sqrt(notch_rad * notch_rad - (notch_rad - dr) * (notch_rad - dr));
ang_sh = Asin(dy_sh / notch_rad);
xc_sh = r_neck + notch_rad;

y0 = 0.0;
y_mid = total_len / 2.0;
y1 = y_mid - dy_sh;
y2 = y_mid + dy_sh;
y3 = total_len;

tol = 0.1;

//------------------------------------------------------------------------------
// 2D axisymmetric half-profile in XY plane (x >= 0, z = 0)
p0 = newp; Point(p0) = {0.0, y0, 0.0};
p1 = newp; Point(p1) = {r_out, y0, 0.0};
p2 = newp; Point(p2) = {r_out, y1, 0.0};
p3 = newp; Point(p3) = {r_out, y2, 0.0};
p4 = newp; Point(p4) = {r_out, y3, 0.0};
p5 = newp; Point(p5) = {0.0, y3, 0.0};

l0 = newl; Line(l0) = {p0, p1};
l1 = newl; Line(l1) = {p1, p2};
c1 = newl; Circle(c1) = {xc_sh, y_mid, 0.0, notch_rad, Pi - ang_sh, Pi + ang_sh};
l2 = newl; Line(l2) = {p3, p4};
l3 = newl; Line(l3) = {p4, p5};
l4 = newl; Line(l4) = {p5, p0};

cl = newll; Curve Loop(cl) = {l0, l1, -c1, l2, l3, l4};
s_prof = news; Plane Surface(s_prof) = {cl};

// Revolve 360 deg around Y axis
Extrude { {0, 1, 0}, {0, 0, 0}, 2*Pi } { Surface{s_prof}; }

//------------------------------------------------------------------------------
// Mesh sizing
MeshSize{ PointsOf{ Volume{:}; } } = mesh_size;

//------------------------------------------------------------------------------
// Physical volumes and surfaces
Physical Volume("notchround-vol") = {Volume{:}};

s_bot() = Surface In BoundingBox{
    -r_out - tol, y0 - tol, -r_out - tol,
     r_out + tol, y0 + tol,  r_out + tol
};
Physical Surface("bc-base-disp") = {s_bot()};

s_top() = Surface In BoundingBox{
    -r_out - tol, y3 - tol, -r_out - tol,
     r_out + tol, y3 + tol,  r_out + tol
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
