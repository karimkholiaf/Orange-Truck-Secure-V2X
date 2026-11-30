--
-- VHDL Architecture AES.aes_control.fsm
--
-- Control unit for the iterative AES-128 core.
--   IDLE : wait for start. load = '1' while start is high so the
--          datapath captures (plaintext xor key) and the key.
--   RUN  : rounds 1..10, one round per clock. Supplies Rcon and
--          flags the last round (no MixColumns).
--   DONE : ciphertext valid, done = '1'. A new start restarts.
--
library IEEE;
use IEEE.STD_LOGIC_1164.ALL;
use IEEE.NUMERIC_STD.ALL;

entity aes_control is
    Port ( clk        : in  STD_LOGIC;
           rst        : in  STD_LOGIC;
           start      : in  STD_LOGIC;
           load       : out STD_LOGIC;
           busy       : out STD_LOGIC;
           last_round : out STD_LOGIC;
           rcon       : out STD_LOGIC_VECTOR (7 downto 0);
           round      : out STD_LOGIC_VECTOR (3 downto 0);
           done       : out STD_LOGIC);
end aes_control;

architecture fsm of aes_control is

    constant IDLE : std_logic_vector(1 downto 0) := "00";
    constant RUN : std_logic_vector(1 downto 0) := "01";
    constant FINISHED : std_logic_vector(1 downto 0) := "10";
    signal state     : std_logic_vector(1 downto 0);
    signal round_cnt : std_logic_vector(3 downto 0);

    type rcon_type is array (1 to 10) of STD_LOGIC_VECTOR (7 downto 0);
    constant RCON_TABLE : rcon_type :=
        (x"01", x"02", x"04", x"08", x"10", x"20", x"40", x"80", x"1B", x"36");

begin

    process(clk, rst)
    begin
        if rst = '1' then
            state     <= IDLE;
            round_cnt <= (others => '0');
        elsif rising_edge(clk) then
            case state is
                when IDLE | FINISHED =>
                    if start = '1' then
                        state     <= RUN;
                        round_cnt <= "0001";
                    end if;
                when RUN =>
                    if unsigned(round_cnt) = 10 then
                        state <= FINISHED;
                    else
                        round_cnt <= std_logic_vector(unsigned(round_cnt) + 1);
                    end if;
                when others => state <= IDLE; round_cnt <= (others=>'0');
            end case;
        end if;
    end process;

    load       <= start when (state = IDLE or state = FINISHED) else '0';
    busy       <= '1' when state = RUN else '0';
    last_round <= '1' when (state = RUN and unsigned(round_cnt) = 10) else '0';
    done       <= '1' when state = FINISHED else '0';
    round      <= std_logic_vector(round_cnt);

    rcon <= RCON_TABLE(to_integer(unsigned(round_cnt)))
                when (unsigned(round_cnt) >= 1 and unsigned(round_cnt) <= 10) else x"00";

end fsm;
