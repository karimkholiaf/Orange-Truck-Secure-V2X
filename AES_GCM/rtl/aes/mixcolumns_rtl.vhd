--
-- VHDL Architecture AES.mixcolumns.rtl
--
-- Mix Columns (team module)
-- Byte indexing changed to match shift_rows / FIPS-197 order:
-- byte 0 is bits 127..120, column c is bytes 4c..4c+3 (row 0 first).
--
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity mixcolumns is
    port (
        state_in  : in  std_logic_vector(127 downto 0);
        state_out : out std_logic_vector(127 downto 0)
    );
end mixcolumns;

architecture rtl of mixcolumns is

    -- GF(2^8) multiplication by 2
    function xtime(b : std_logic_vector(7 downto 0)) return std_logic_vector is
        variable temp : std_logic_vector(7 downto 0);
    begin
        if b(7) = '1' then
            temp := std_logic_vector(shift_left(unsigned(b), 1) xor x"1B");
        else
            temp := std_logic_vector(shift_left(unsigned(b), 1));
        end if;
        return temp;
    end function;

    -- multiply by 2
    function mul2(b : std_logic_vector(7 downto 0)) return std_logic_vector is
    begin
        return xtime(b);
    end function;

    -- multiply by 3
    function mul3(b : std_logic_vector(7 downto 0)) return std_logic_vector is
    begin
        return std_logic_vector(unsigned(xtime(b)) xor unsigned(b));
    end function;


begin

    process(state_in)
        variable s  : std_logic_vector(127 downto 0);
        variable b0, b1, b2, b3 : std_logic_vector(7 downto 0);
        variable r0, r1, r2, r3 : std_logic_vector(7 downto 0);
    begin

        s := state_in;

        for col in 0 to 3 loop

            b0 := s(127-col*32 downto 120-col*32);
            b1 := s(119-col*32 downto 112-col*32);
            b2 := s(111-col*32 downto 104-col*32);
            b3 := s(103-col*32 downto 96-col*32);

            -- MixColumns equations
            r0 := std_logic_vector(
                  unsigned(mul2(b0)) xor unsigned(mul3(b1)) xor unsigned(b2) xor unsigned(b3));

            r1 := std_logic_vector(
                  unsigned(b0) xor unsigned(mul2(b1)) xor unsigned(mul3(b2)) xor unsigned(b3));

            r2 := std_logic_vector(
                  unsigned(b0) xor unsigned(b1) xor unsigned(mul2(b2)) xor unsigned(mul3(b3)));

            r3 := std_logic_vector(
                  unsigned(mul3(b0)) xor unsigned(b1) xor unsigned(b2) xor unsigned(mul2(b3)));

            -- store back
            s((127 - col*32) downto (120 - col*32)) := r0;
            s((119 - col*32) downto (112 - col*32)) := r1;
            s((111 - col*32) downto (104 - col*32)) := r2;
            s((103 - col*32) downto (96  - col*32)) := r3;

        end loop;

        state_out <= s;

    end process;

end rtl;
