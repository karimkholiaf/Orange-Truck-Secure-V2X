library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use work.gcm_pkg.all;
-- Bit-serial GF(2^128) multiplier, NIST SP 800-38D Algorithm 1.
-- start accepted only while busy=0; done is a one-clock pulse.
entity gf128_mul is
  port(clk, rst, start : in std_logic;
       x, h : in block128;
       product : out block128;
       busy, done : out std_logic);
end;
architecture rtl of gf128_mul is
  signal a, v, z : block128;
  signal active : std_logic;
  signal count : std_logic_vector(6 downto 0);
begin
  busy <= active;
  process(clk, rst)
    variable next_z : block128;
  begin
    if rst='1' then
      a <= (others=>'0'); v <= (others=>'0');
      z <= (others=>'0'); product <= (others=>'0');
      active <= '0'; done <= '0'; count <= (others=>'0');
    elsif rising_edge(clk) then
      done <= '0';
      if active='0' then
        if start='1' then
          a<=x; v<=h; z<=(others=>'0'); count<=(others=>'0'); active<='1';
        end if;
      else
        next_z := z;
        if a(127-to_integer(unsigned(count)))='1' then next_z := z xor v; end if;
        z <= next_z;
        if v(0)='1' then
          v <= ('0' & v(127 downto 1)) xor
               x"E1000000000000000000000000000000";
        else
          v <= '0' & v(127 downto 1);
        end if;
        if count="1111111" then
          product<=next_z; active<='0'; done<='1';
        else count<=std_logic_vector(unsigned(count)+1);
        end if;
      end if;
    end if;
  end process;
end;
