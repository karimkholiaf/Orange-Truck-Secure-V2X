--
-- VHDL Architecture AES.shift_rows.Behavioral
--
-- Shift Rows (team module)
--
library IEEE;
use IEEE.STD_LOGIC_1164.ALL;

entity shift_rows is
    Port ( state_in  : in  STD_LOGIC_VECTOR (127 downto 0);
           state_out : out STD_LOGIC_VECTOR (127 downto 0));
end shift_rows;

architecture Behavioral of shift_rows is
begin
    -- Row 0: No shift
    state_out(127 downto 120) <= state_in(127 downto 120);
    state_out(95 downto 88)   <= state_in(95 downto 88);
    state_out(63 downto 56)   <= state_in(63 downto 56);
    state_out(31 downto 24)   <= state_in(31 downto 24);

    -- Row 1: Shift left by 1 byte
    state_out(119 downto 112) <= state_in(87 downto 80);
    state_out(87 downto 80)   <= state_in(55 downto 48);
    state_out(55 downto 48)   <= state_in(23 downto 16);
    state_out(23 downto 16)   <= state_in(119 downto 112);

    -- Row 2: Shift left by 2 bytes
    state_out(111 downto 104) <= state_in(47 downto 40);
    state_out(79 downto 72)   <= state_in(15 downto 8);
    state_out(47 downto 40)   <= state_in(111 downto 104);
    state_out(15 downto 8)    <= state_in(79 downto 72);

    -- Row 3: Shift left by 3 bytes
    state_out(103 downto 96)  <= state_in(7 downto 0);
    state_out(71 downto 64)   <= state_in(103 downto 96);
    state_out(39 downto 32)   <= state_in(71 downto 64);
    state_out(7 downto 0)     <= state_in(39 downto 32);
end Behavioral;
