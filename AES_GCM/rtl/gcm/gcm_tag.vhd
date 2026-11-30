library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use work.gcm_pkg.all;
-- Final tag = AES(J0) XOR GHASH. Latch expected tag at transaction start.
-- accepted is not asserted until verify; output buffering gates on accepted.
entity gcm_tag is
 port(clk,rst,clear,load_tag,verify,decrypt: in std_logic;
 expected_tag,mask,digest: in block128;
 tag_out: out block128; tag_match,auth_ok: out std_logic);
end;
architecture rtl of gcm_tag is signal expected_q,tag_q: block128;signal match_q: std_logic;
begin
 match_q<='1' when decrypt='0' or tag_q=expected_q else '0';
 tag_match<=match_q;tag_out<=tag_q;
 process(clk,rst) begin
  if rst='1' then expected_q<=(others=>'0');tag_q<=(others=>'0');auth_ok<='0';
  elsif rising_edge(clk) then
   if clear='1' then expected_q<=expected_tag;tag_q<=(others=>'0');auth_ok<='0';
   else
    if load_tag='1' then tag_q<=mask xor digest;end if;
    if verify='1' then auth_ok<=match_q;end if;
   end if;
  end if;
 end process;
end;
