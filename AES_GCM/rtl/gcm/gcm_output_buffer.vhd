library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use work.gcm_pkg.all;
-- Fixed demonstration profile: up to 4096 payload bytes (256 blocks).
-- Stores results but releases NOTHING until accepted. Reset invalidates access,
-- rather than erasing RAM; this is not a secure memory-zeroization mechanism.
entity gcm_output_buffer is
 port(clk,rst,clear,write_en,verify,emit,accepted,out_ready: in std_logic;
 text_bytes: in std_logic_vector(12 downto 0);write_data: in block128;
 data_out: out block128;out_bytes: out std_logic_vector(4 downto 0);
 out_valid,out_last: out std_logic);
end;
architecture rtl of gcm_output_buffer is
 type ram_t is array(0 to 255) of block128;signal ram:ram_t;
 signal wr,rd: std_logic_vector(7 downto 0);
 signal length_q,remaining:std_logic_vector(12 downto 0);
begin
 out_valid<=emit and accepted;
 data_out<=ram(to_integer(unsigned(rd))) when emit='1' and accepted='1' else (others=>'0');
 out_bytes<=block_bytes(remaining) when emit='1' and accepted='1' else (others=>'0');
 out_last<='1' when emit='1' and accepted='1' and unsigned(remaining)<=16 else '0';
 -- Separate RAM write process allows Quartus to infer FPGA memory blocks.
 process(clk) begin
  if rising_edge(clk) then
   if rst='0' and clear='0' and write_en='1' then ram(to_integer(unsigned(wr)))<=write_data;end if;
  end if;
 end process;
 process(clk,rst) begin
  if rst='1' then wr<=(others=>'0');rd<=(others=>'0');remaining<=(others=>'0');length_q<=(others=>'0');
  elsif rising_edge(clk) then
   if clear='1' then wr<=(others=>'0');rd<=(others=>'0');remaining<=(others=>'0');length_q<=text_bytes;
   else
    if write_en='1' and unsigned(wr)<255 then wr<=std_logic_vector(unsigned(wr)+1);end if;
    if verify='1' then remaining<=length_q;end if;
    if emit='1' and accepted='1' and out_ready='1' then
     if unsigned(remaining)<=16 then remaining<=(others=>'0');else remaining<=std_logic_vector(unsigned(remaining)-16);rd<=std_logic_vector(unsigned(rd)+1);end if;
    end if;
   end if;
  end if;
 end process;
end;
