library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use work.gcm_pkg.all;
-- One counter register reused for every payload block; only low 32 bits increment.
entity gcm_counter is
 port(clk,rst,init,advance: in std_logic; j0: in block128; counter: out block128);
end;
architecture rtl of gcm_counter is signal q: block128;
begin
 counter<=q;
 process(clk,rst) begin
  if rst='1' then q<=(others=>'0');
  elsif rising_edge(clk) then
   if init='1' then q<=inc32(j0);elsif advance='1' then q<=inc32(q);end if;
  end if;
 end process;
end;
