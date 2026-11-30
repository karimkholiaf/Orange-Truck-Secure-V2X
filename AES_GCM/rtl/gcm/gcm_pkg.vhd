library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
package gcm_pkg is
  subtype block128 is std_logic_vector(127 downto 0);
  -- GCM increments only the least-significant 32 bits.
  function inc32(x : block128) return block128;
  -- Valid bytes occupy the most-significant end of the block.
  function pad_block(x : block128; n : std_logic_vector(4 downto 0)) return block128;
  function block_bytes(remaining : std_logic_vector(12 downto 0)) return std_logic_vector;
end package;
package body gcm_pkg is
  function inc32(x : block128) return block128 is
  begin
    return x(127 downto 32) &
      std_logic_vector(unsigned(x(31 downto 0)) + 1);
  end;
  function pad_block(x : block128; n : std_logic_vector(4 downto 0)) return block128 is
    variable y : block128 := (others => '0');
  begin
    for i in 0 to 15 loop
      if i < to_integer(unsigned(n)) then
        y(127-i*8 downto 120-i*8) := x(127-i*8 downto 120-i*8);
      end if;
    end loop;
    return y;
  end;
  function block_bytes(remaining : std_logic_vector(12 downto 0)) return std_logic_vector is
  begin
    if unsigned(remaining) > 16 then return "10000"; else return remaining(4 downto 0); end if;
  end;
end package body;
