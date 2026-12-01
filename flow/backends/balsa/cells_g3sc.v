// Structural mappings into the same FlexIC cells used by the copied FlaxC flow.
// Port order matches Balsa's example technology. Feedback is preserved in APR.
module AND2(output out,input in0,in1);
  AND2_X1RL_T5 u(.Y(out),.A1(in0),.A2(in1));
endmodule
module AND3(output out,input in0,in1,in2);
  AND3_X1RL_T5 u(.Y(out),.A1(in0),.A2(in1),.A3(in2));
endmodule
module OR2(output out,input in0,in1);
  OR2_X1RL_T5 u(.Y(out),.A1(in0),.A2(in1));
endmodule
module OR3(output out,input in0,in1,in2);
  OR3_X1RL_T5 u(.Y(out),.A1(in0),.A2(in1),.A3(in2));
endmodule
module NOR2(output out,input in0,in1);
  NOR2_X1RL_T5 u(.Y(out),.A1(in0),.A2(in1));
endmodule
module NOR3(output out,input in0,in1,in2);
  NOR3_X1RL_T5 u(.Y(out),.A1(in0),.A2(in1),.A3(in2));
endmodule
module NAND2(output out,input in0,in1);
  NAND2_X1RL_T5 u(.Y(out),.A1(in0),.A2(in1));
endmodule
module NAND3(output out,input in0,in1,in2);
  NAND3_X1RL_T5 u(.Y(out),.A1(in0),.A2(in1),.A3(in2));
endmodule
module INV(output out,input in);
  INV_X1RL_T5 u(.Y(out),.A(in));
endmodule
module XOR2(output out,input in0,in1);
  XOR2_X1RL_T5 u(.Y(out),.A1(in0),.A2(in1));
endmodule
module MUX2(output out,input in0,in1,sel);
  MX2_X1RL_T5 u(.Y(out),.A(in0),.B(in1),.S(sel));
endmodule
module NMUX2(output out,input in0,in1,sel);
  MXI2_X1RL_T5 u(.Y(out),.A(in0),.B(in1),.S(sel));
endmodule
module DEMUX2(input in,output out0,out1,input sel);
  wire nsel;
  INV_X1RL_T5 u_inv(.A(sel),.Y(nsel));
  AND2_X1RL_T5 u0(.A1(in),.A2(nsel),.Y(out0));
  AND2_X1RL_T5 u1(.A1(in),.A2(sel),.Y(out1));
endmodule
module LATCH(input enable,in,output out);
  LAT_X1PC_T5 u(.Q(out),.QN(),.D(in),.E(enable));
endmodule
module C2(output out,input in0,in1);
  wire any,all,nxt_n;
  OR2_X1RL_T5 c_or(.A1(in0),.A2(in1),.Y(any));
  AND2_X1RL_T5 c_and(.A1(in0),.A2(in1),.Y(all));
  AOI21_X1RL_T5 c_fb(.A1(any),.A2(out),.B(all),.Y(nxt_n));
  INV_X1RL_T5 c_out(.A(nxt_n),.Y(out));
endmodule
module C3(output out,input in0,in1,in2);
  wire any,all,nxt_n;
  OR3_X1RL_T5 c_or(.A1(in0),.A2(in1),.A3(in2),.Y(any));
  AND3_X1RL_T5 c_and(.A1(in0),.A2(in1),.A3(in2),.Y(all));
  AOI21_X1RL_T5 c_fb(.A1(any),.A2(out),.B(all),.Y(nxt_n));
  INV_X1RL_T5 c_out(.A(nxt_n),.Y(out));
endmodule
module C2R(output out,input in0,in1,reset);
  wire any,all,nxt_n;
  OR2_X1RL_T5 c_or(.A1(in0),.A2(in1),.Y(any));
  AND2_X1RL_T5 c_and(.A1(in0),.A2(in1),.Y(all));
  AOI21_X1RL_T5 c_fb(.A1(any),.A2(out),.B(all),.Y(nxt_n));
  NOR2_X1RL_T5 c_out(.A1(nxt_n),.A2(reset),.Y(out));
endmodule
// Asymmetric inverting C-element. ins=0 sets out, ins=inp=1 clears it.
module NC2P(output out,input ins,inp);
  wire nout;
  INV_X1RL_T5 n_hold(.A(out),.Y(nout));
  OAI21_X1RL_T5 n_fb(.A1(inp),.A2(nout),.B(ins),.Y(out));
endmodule
// Asymmetric C-element. ins=1 sets out, ins=inn=0 clears it.
module C2N(output out,input ins,inn);
  wire nout;
  AOI21_X1RL_T5 c_fb(.A1(inn),.A2(out),.B(ins),.Y(nout));
  INV_X1RL_T5 c_out(.A(nout),.Y(out));
endmodule
// Reset sets the complemented storage node high independently of feedback.
module RESET_NOR2(output out,input in0,in1,reset);
  wire nreset;
  INV_X1RL_T5 reset_inv(.A(reset),.Y(nreset));
  OAI21_X1RL_T5 storage_gate(.A1(in0),.A2(in1),.B(nreset),.Y(out));
endmodule
// Physical delay element for the bundled-data write-acknowledgement path.
module TARGET_DELAY(output out,input in);
  DLY4_X1RL_T5 u(.A(in),.Y(out));
endmodule
