--
-- VHDL Architecture AES.key_expansion.rtl
--
-- One step of the AES-128 key schedule: computes round key i
-- from round key i-1 and the round constant Rcon(i).
--   temp = SubWord(RotWord(w3)) xor (Rcon & 000000)
--   w4 = w0 xor temp, w5 = w1 xor w4, w6 = w2 xor w5, w7 = w3 xor w6
-- SubWord reuses the sub_byte S-box block.
--
library IEEE;
use IEEE.STD_LOGIC_1164.ALL;

entity key_expansion is
    Port ( key_in  : in  STD_LOGIC_VECTOR (127 downto 0);
           rcon    : in  STD_LOGIC_VECTOR (7 downto 0);
           key_out : out STD_LOGIC_VECTOR (127 downto 0));
end key_expansion;

architecture rtl of key_expansion is

    component sub_byte
        Port ( SubBytes_in  : in  STD_LOGIC_VECTOR (127 downto 0);
               SubBytes_out : out STD_LOGIC_VECTOR (127 downto 0));
    end component;

    signal w0, w1, w2, w3     : STD_LOGIC_VECTOR (31 downto 0);
    signal w4, w5, w6, w7     : STD_LOGIC_VECTOR (31 downto 0);
    signal rot_word, sub_word : STD_LOGIC_VECTOR (31 downto 0);
    signal temp               : STD_LOGIC_VECTOR (31 downto 0);
    signal sbox_in, sbox_out  : STD_LOGIC_VECTOR (127 downto 0);

begin

    -- split previous round key into 4 words
    w0 <= key_in(127 downto 96);
    w1 <= key_in(95 downto 64);
    w2 <= key_in(63 downto 32);
    w3 <= key_in(31 downto 0);

    -- RotWord: 1-byte circular left shift
    rot_word <= w3(23 downto 0) & w3(31 downto 24);

    -- SubWord: S-box on each byte (only the low 32 bits are used)
    sbox_in <= x"000000000000000000000000" & rot_word;

    U_SBOX : sub_byte
        port map ( SubBytes_in  => sbox_in,
                   SubBytes_out => sbox_out );

    sub_word <= sbox_out(31 downto 0);

    -- XOR round constant into the leftmost byte
    temp <= sub_word xor (rcon & x"000000");

    w4 <= w0 xor temp;
    w5 <= w1 xor w4;
    w6 <= w2 xor w5;
    w7 <= w3 xor w6;

    key_out <= w4 & w5 & w6 & w7;

end rtl;
