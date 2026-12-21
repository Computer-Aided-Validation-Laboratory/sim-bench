//==============================================================================
// Gmsh 3D pure-hexahedral O-grid cylindrical dumbbell (HEX8/HEX20/HEX27)
//==============================================================================
SetFactory("Built-in");

General.Terminal = 1;

//_* MOOSEHERDER VARIABLES - START
file_name = "dumbbell_3d_quad9.msh";

// Geometric variables (mm)
outer_diam = 20.0;
gauge_diam = 10.0;
gauge_len = 50.0;
shoulder_rad = 10.0;
total_len = 90.0;

// Mesh variables
mesh_ref = 1;
mesh_size = 3.0;
elem_order = 2;
second_order_incomplete = 0;
num_threads = 4;
//** MOOSEHERDER VARIABLES - END

r_out = outer_diam / 2.0;
r_gauge = gauge_diam / 2.0;
dr = r_out - r_gauge;
dy_sh = Sqrt(shoulder_rad * shoulder_rad - (shoulder_rad - dr) * (shoulder_rad - dr));

y_vals[] = {
    0.0,
    (total_len - gauge_len) / 2.0 - dy_sh,
    (total_len - gauge_len) / 2.0,
    (total_len + gauge_len) / 2.0,
    (total_len + gauge_len) / 2.0 + dy_sh,
    total_len
};
r_vals[] = { r_out, r_out, r_gauge, r_gauge, r_out, r_out };

n_c = 4 * mesh_ref;
n_r = 2 * mesh_ref;
n_seg[] = { 3 * mesh_ref, 3 * mesh_ref, 12 * mesh_ref, 3 * mesh_ref, 3 * mesh_ref };

// Create 6 axial O-grid cross-sections
For k In {0:5}
    yk = y_vals[k];
    rk = r_vals[k];
    ak = 0.45 * rk;
    dk = rk / Sqrt(2.0);

    p_ctr[k] = newp; Point(p_ctr[k]) = {0.0, yk, 0.0};

    pi0[k] = newp; Point(pi0[k]) = { ak, yk,  ak};
    pi1[k] = newp; Point(pi1[k]) = {-ak, yk,  ak};
    pi2[k] = newp; Point(pi2[k]) = {-ak, yk, -ak};
    pi3[k] = newp; Point(pi3[k]) = { ak, yk, -ak};

    po0[k] = newp; Point(po0[k]) = { dk, yk,  dk};
    po1[k] = newp; Point(po1[k]) = {-dk, yk,  dk};
    po2[k] = newp; Point(po2[k]) = {-dk, yk, -dk};
    po3[k] = newp; Point(po3[k]) = { dk, yk, -dk};

    li0[k] = newl; Line(li0[k]) = {pi0[k], pi1[k]};
    li1[k] = newl; Line(li1[k]) = {pi1[k], pi2[k]};
    li2[k] = newl; Line(li2[k]) = {pi2[k], pi3[k]};
    li3[k] = newl; Line(li3[k]) = {pi3[k], pi0[k]};

    co0[k] = newl; Circle(co0[k]) = {po0[k], p_ctr[k], po1[k]};
    co1[k] = newl; Circle(co1[k]) = {po1[k], p_ctr[k], po2[k]};
    co2[k] = newl; Circle(co2[k]) = {po2[k], p_ctr[k], po3[k]};
    co3[k] = newl; Circle(co3[k]) = {po3[k], p_ctr[k], po0[k]};

    lr0[k] = newl; Line(lr0[k]) = {pi0[k], po0[k]};
    lr1[k] = newl; Line(lr1[k]) = {pi1[k], po1[k]};
    lr2[k] = newl; Line(lr2[k]) = {pi2[k], po2[k]};
    lr3[k] = newl; Line(lr3[k]) = {pi3[k], po3[k]};

    Transfinite Curve {li0[k], li1[k], li2[k], li3[k], co0[k], co1[k], co2[k], co3[k]} = n_c + 1;
    Transfinite Curve {lr0[k], lr1[k], lr2[k], lr3[k]} = n_r + 1;

    clc = newll; Curve Loop(clc) = {li0[k], li1[k], li2[k], li3[k]};
    sc[k] = news; Plane Surface(sc[k]) = {clc};

    cl0 = newll; Curve Loop(cl0) = {li0[k], lr1[k], -co0[k], -lr0[k]};
    s0[k] = news; Plane Surface(s0[k]) = {cl0};

    cl1 = newll; Curve Loop(cl1) = {li1[k], lr2[k], -co1[k], -lr1[k]};
    s1[k] = news; Plane Surface(s1[k]) = {cl1};

    cl2 = newll; Curve Loop(cl2) = {li2[k], lr3[k], -co2[k], -lr2[k]};
    s2[k] = news; Plane Surface(s2[k]) = {cl2};

    cl3 = newll; Curve Loop(cl3) = {li3[k], lr0[k], -co3[k], -lr3[k]};
    s3[k] = news; Plane Surface(s3[k]) = {cl3};

    Transfinite Surface {sc[k], s0[k], s1[k], s2[k], s3[k]};
    Recombine Surface {sc[k], s0[k], s1[k], s2[k], s3[k]};
EndFor

// Connect consecutive axial stations with 5 structured hex blocks each
vols[] = {};
For k In {0:4}
    vi0 = newl; Line(vi0) = {pi0[k], pi0[k+1]};
    vi1 = newl; Line(vi1) = {pi1[k], pi1[k+1]};
    vi2 = newl; Line(vi2) = {pi2[k], pi2[k+1]};
    vi3 = newl; Line(vi3) = {pi3[k], pi3[k+1]};

    If (k == 1 || k == 3)
        y_sh_c = (k == 1) ? y_vals[2] : y_vals[3];
        d_sh_c = (r_gauge + shoulder_rad) / Sqrt(2.0);
        pc_sh0 = newp; Point(pc_sh0) = { d_sh_c, y_sh_c,  d_sh_c};
        pc_sh1 = newp; Point(pc_sh1) = {-d_sh_c, y_sh_c,  d_sh_c};
        pc_sh2 = newp; Point(pc_sh2) = {-d_sh_c, y_sh_c, -d_sh_c};
        pc_sh3 = newp; Point(pc_sh3) = { d_sh_c, y_sh_c, -d_sh_c};
        vo0 = newl; Circle(vo0) = {po0[k], pc_sh0, po0[k+1]};
        vo1 = newl; Circle(vo1) = {po1[k], pc_sh1, po1[k+1]};
        vo2 = newl; Circle(vo2) = {po2[k], pc_sh2, po2[k+1]};
        vo3 = newl; Circle(vo3) = {po3[k], pc_sh3, po3[k+1]};
    Else
        vo0 = newl; Line(vo0) = {po0[k], po0[k+1]};
        vo1 = newl; Line(vo1) = {po1[k], po1[k+1]};
        vo2 = newl; Line(vo2) = {po2[k], po2[k+1]};
        vo3 = newl; Line(vo3) = {po3[k], po3[k+1]};
    EndIf

    Transfinite Curve {vi0, vi1, vi2, vi3, vo0, vo1, vo2, vo3} = n_seg[k] + 1;

    // Inner vertical faces
    cl_fi0 = newll; Curve Loop(cl_fi0) = {li0[k], vi1, -li0[k+1], -vi0};
    fi0 = news; Surface(fi0) = {cl_fi0};
    cl_fi1 = newll; Curve Loop(cl_fi1) = {li1[k], vi2, -li1[k+1], -vi1};
    fi1 = news; Surface(fi1) = {cl_fi1};
    cl_fi2 = newll; Curve Loop(cl_fi2) = {li2[k], vi3, -li2[k+1], -vi2};
    fi2 = news; Surface(fi2) = {cl_fi2};
    cl_fi3 = newll; Curve Loop(cl_fi3) = {li3[k], vi0, -li3[k+1], -vi3};
    fi3 = news; Surface(fi3) = {cl_fi3};

    // Radial vertical faces
    cl_fr0 = newll; Curve Loop(cl_fr0) = {lr0[k], vo0, -lr0[k+1], -vi0};
    fr0 = news; Surface(fr0) = {cl_fr0};
    cl_fr1 = newll; Curve Loop(cl_fr1) = {lr1[k], vo1, -lr1[k+1], -vi1};
    fr1 = news; Surface(fr1) = {cl_fr1};
    cl_fr2 = newll; Curve Loop(cl_fr2) = {lr2[k], vo2, -lr2[k+1], -vi2};
    fr2 = news; Surface(fr2) = {cl_fr2};
    cl_fr3 = newll; Curve Loop(cl_fr3) = {lr3[k], vo3, -lr3[k+1], -vi3};
    fr3 = news; Surface(fr3) = {cl_fr3};

    // Outer curved faces
    cl_fo0 = newll; Curve Loop(cl_fo0) = {co0[k], vo1, -co0[k+1], -vo0};
    fo0 = news; Surface(fo0) = {cl_fo0};
    cl_fo1 = newll; Curve Loop(cl_fo1) = {co1[k], vo2, -co1[k+1], -vo1};
    fo1 = news; Surface(fo1) = {cl_fo1};
    cl_fo2 = newll; Curve Loop(cl_fo2) = {co2[k], vo3, -co2[k+1], -vo2};
    fo2 = news; Surface(fo2) = {cl_fo2};
    cl_fo3 = newll; Curve Loop(cl_fo3) = {co3[k], vo0, -co3[k+1], -vo3};
    fo3 = news; Surface(fo3) = {cl_fo3};

    Transfinite Surface {fi0, fi1, fi2, fi3, fr0, fr1, fr2, fr3, fo0, fo1, fo2, fo3};
    Recombine Surface {fi0, fi1, fi2, fi3, fr0, fr1, fr2, fr3, fo0, fo1, fo2, fo3};

    slc = newsl; Surface Loop(slc) = {sc[k], sc[k+1], fi0, fi1, fi2, fi3};
    vc = newv; Volume(vc) = {slc};

    sl0 = newsl; Surface Loop(sl0) = {s0[k], s0[k+1], fi0, fr1, fo0, fr0};
    v0 = newv; Volume(v0) = {sl0};

    sl1 = newsl; Surface Loop(sl1) = {s1[k], s1[k+1], fi1, fr2, fo1, fr1};
    v1 = newv; Volume(v1) = {sl1};

    sl2 = newsl; Surface Loop(sl2) = {s2[k], s2[k+1], fi2, fr3, fo2, fr2};
    v2 = newv; Volume(v2) = {sl2};

    sl3 = newsl; Surface Loop(sl3) = {s3[k], s3[k+1], fi3, fr0, fo3, fr3};
    v3 = newv; Volume(v3) = {sl3};

    Transfinite Volume {vc, v0, v1, v2, v3};
    Recombine Volume {vc, v0, v1, v2, v3};
    vols[] += {vc, v0, v1, v2, v3};
EndFor

Physical Volume("dumbbell-vol") = {vols[]};
Physical Surface("bc-base-disp") = {sc[0], s0[0], s1[0], s2[0], s3[0]};
Physical Surface("bc-top-disp") = {sc[5], s0[5], s1[5], s2[5], s3[5]};

General.NumThreads = num_threads;
Mesh.ElementOrder = elem_order;
Mesh.SecondOrderLinear = 0;
Mesh.SecondOrderIncomplete = second_order_incomplete;
Mesh.HighOrderOptimize = 2;
Mesh 3;

Save Str(file_name);
