library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use work.gcm_pkg.all;
-- Transaction registers and AES operand selection. AES itself is a separate block.
-- select 0 = zero (derive H); 1 = J0 (tag mask); 2 = current counter.
entity gcm_context is
 port(clk,rst,load,load_h,load_mask,decrypt_in: in std_logic;
 key_in: in block128; iv_in: in std_logic_vector(95 downto 0);
 aes_select: in std_logic_vector(1 downto 0); counter_in,aes_result: in block128;
 key_q,aes_input,h,j0,mask: out block128; decrypt_q: out std_logic);
end;
architecture rtl of gcm_context is
 signal j0_reg: block128;
begin
 j0<=j0_reg;
 aes_input<=(others=>'0') when aes_select="00" else j0_reg when aes_select="01" else counter_in;
 process(clk,rst) begin
  if rst='1' then
   key_q<=(others=>'0');j0_reg<=(others=>'0');h<=(others=>'0');mask<=(others=>'0');decrypt_q<='0';
  elsif rising_edge(clk) then
   if load='1' then key_q<=key_in;j0_reg<=iv_in & x"00000001";decrypt_q<=decrypt_in;end if;
   if load_h='1' then h<=aes_result;end if;
   if load_mask='1' then mask<=aes_result;end if;
  end if;
 end process;
end;
