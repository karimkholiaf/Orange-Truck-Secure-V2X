library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use work.gcm_pkg.all;
-- GHASH feedback register. The multiplier is separate and visible in the schematic.
entity gcm_hash_accumulator is
 port(clk,rst,clear,mul_done: in std_logic;
 block_in,product: in block128; mul_input: out block128);
end;
architecture rtl of gcm_hash_accumulator is signal accumulator: block128;
begin
 mul_input<=accumulator xor block_in;
 process(clk,rst) begin
  if rst='1' then accumulator<=(others=>'0');
  elsif rising_edge(clk) then
   if clear='1' then accumulator<=(others=>'0');elsif mul_done='1' then accumulator<=product;end if;
  end if;
 end process;
end;
