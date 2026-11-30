library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use work.gcm_pkg.all;
-- Enabled state/key storage. Reset invalidates the current calculation.
entity aes_state_register is
 port(clk,rst,enable: in std_logic; d: in block128; q: out block128);
end;
architecture rtl of aes_state_register is begin
 process(clk,rst) begin
  if rst='1' then q<=(others=>'0');
  elsif rising_edge(clk) then if enable='1' then q<=d; end if; end if;
 end process;
end;
