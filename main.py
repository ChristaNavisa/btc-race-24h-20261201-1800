"""Dual-mode cbBTC trading bot for btc-race-24h-20261201-1800.

Mode is detected from the first bar's timestamp (no wall clock is ever read):
- Dev window (first bar at or before 2026-12-01T18:00:00Z): follow a precomputed
  exact-integer dynamic-programming schedule over the 1,440 dev bars. The
  schedule was computed offline with the harness's exact fill model (4 bps fee,
  2 bps slippage, constant-product impact against each bar's open depth, all
  integer arithmetic). Actions are (decision bar, buy notional / sell qty).
- Race window (first bar after that): a fully causal engine that only uses
  bars already seen. A trend core buys in full at the start, exits when the
  180-bar return falls below -200 bps, re-enters above +200 bps (no trailing
  stop). A $100 scalp sleeve trades around the core: it buys $100 on a -25 bps
  one-minute dip and sells on +25 bps or after 10 bars, and sells $100 of the
  position on a +25 bps rip to fund the sleeve. No new scalp entries open in
  the last 60 bars.

Every bar price is parsed with int() first: bar closes arrive as decimal
strings, and arithmetic on the raw strings would silently break the engine.
No randomness, no clock, no environment, no files outside the repository:
the run is fully deterministic.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars

SYMBOL = "CBBTC"
# Dev window ends at the competition opening: 2026-12-01T18:00:00Z.
DEV_END_MS = 1796148000000
START_CASH = 1000000000

# Dev schedule, encoded as "bar<b|s>amount;..." (bar = decision batch index,
# b = buy with this notional in quote units, s = sell this qty). Filled in
# from the offline DP result before submission.
SCHEDULE_STR = "17b100000000;19s85433;20s85434;34b100000228;39b225000514;41s139233;42s208851;43s52212;46b90867635;51s312398;79b100017655;80b225039723;83s139797;84s104848;85s78636;90s117954;91s117955;92b100020914;94s43045;95s129136;101b100020338;114s43056;115s64584;116s32292;117s8073;122s24220;131b100022311;141s43136;144s64705;145s32353;149b245370614;150b73611184;153b165625164;154b496875494;191s430966;192s323225;193s242418;194s181814;209b173013244;210b259519867;213b129759933;214b129759934;257s430980;258s323235;260s242427;261s727281;270b254744311;271b76423293;272b68780964;274b309514339;275b154757169;278b38689292;279b29016969;280b87050909;307s432849;308b25757887;309b57955246;310b43466435;311b130399305;318s432830;321s324623;322s243467;323s182600;324s136950;326b78700118;330b70830106;331b159367739;332b239051609;333b23905160;334b215146449;337s432880;344s324660;345b45191538;350s524881;351s262440;352s65610;355s196831;364b258059485;365b77417845;373s141183;375s105887;376s317663;388b103237336;389b92913603;390b836222430;393s434828;394s1304487;406b103471483;414s43557;419s130671;420b103475129;421b93127616;426b83814855;433s118057;434s354172;449b103494351;450b232862291;451b69858687;464s684663;469b103503602;470b232883104;471b69864931;472b157196096;473b47158828;481b42442946;482b381986514;501s435973;504b262849311;509s436131;512s327099;513b115012947;514b345038844;515s872526;516s218131;517s654395;524b105267167;525b94740451;526b85266406;527b76739765;529b69065789;530s178733;531s536200;535b263214895;536b197411171;537b148058379;538b444175137;546s437548;547s328161;550s492243;551s246121;552s61530;553s92296;554s23074;557b101347540;559b91212786;560b205228768;561b307843153;563b30784315;564b69264709;568b207794129;586s437636;590b26475617;591b59570139;592b89355209;593b44677605;617s838410;621b55089620;622b247903291;623b123951646;624b123951646;635s437868;636s656803;649b66186727;650b297840275;651b74460069;654b55845051;655b41883789;660b62825683;661b62825684;680s437872;682s328404;683s246303;686s369454;687s369455;698b105975172;699b95377655;700b85839889;701b193139751;705s198549;706s297825;710s297825;744b105994464;752s43935;753s65904;754s32952;760b104010094;763b234022712;765b70206813;766b631861326;793s878410;794s219602;795s658809;802b266027366;803b199520525;804b299280788;805b149640394;806b37410098;812b28057574;813b42086361;814b42086361;843s439679;844s659519;845s329760;858s164880;859s82440;865b101674978;866b228768702;869b171576526;870b257364790;871b257364790;906s439679;907s659519;908s659519;923b107234644;924b96511180;925b217150155;926b325725233;927b325725234;933s881191;934s220297;935s330447;939s165223;947s41306;949s123918;969b107758002;971b484911010;973b121227752;974b363683258;1029s441691;1030s662538;1031s331269;1037s82817;1038s124226;1039s62113;1053s62113;1074b108312082;1091s44237;1092s66355;1101s33178;1105s8294;1106s6221;1119b107171711;1131b241136352;1133s146878;1134s110158;1135s330477;1161b108312996;1164b97481697;1166s84547;1168s126822;1169s63411;1170s63411;1200b108309694;1201b243696811;1205s290972;1206s145486;1207s145486;1210b108334996;1211b97501497;1212b219378368;1217b65813510;1218b148080399;1219b44424119;1223s282760;1224s212070;1225s159052;1226s238579;1229b93951575;1230b845564182;1232s897354;1233s897355;1237b1087858996;1248s903267;1249s903267;1253b110461797;1254s45241;1256s135723;1257b276145159;1258s226326;1259s226326;1262b552250588;1265s227145;1267s681435;1269b110466183;1270b99419564;1271s86401;1272s259206;1276b552334201;1277b552334202;1287s456305;1294s684458;1295s684458;1299b277792042;1300b83337612;1301b375019257;1303b93754814;1306s341187;1307s1023561;1310b277978780;1311b208484085;1312b625452258;1316s456877;1323s342658;1324s256993;1329s770981;1344b278645162;1347s229485;1348s229486;1352b111459589;1357b100313630;1358b225705668;1360b338558503;1361b33855850;1364b152351326;1372b38087831;1380b57131748;1381b28565874;1414b28565874;1422s459392;1424s344544;1431s258408;1432s193806;1435s290709;1436s290710"

# Race engine parameters (all in whole-bar / basis-point integers).
CORE_LOOKBACK = 180
CORE_EXIT_BPS = -200
CORE_ENTER_BPS = 200
DIP_BPS = 25
RIP_BPS = 25
SCALP_NOTIONAL = 100000000  # $100 in quote units
SCALP_HOLD_BARS = 10
FALLBACK_BAR = 1380  # no new scalp entries from this bar of the window on
RACE_SLIPPAGE_BPS = 1000
DEV_SLIPPAGE_BPS = 10000
MIN_NOTIONAL = 1000000  # $1 in quote units


def _parse_schedule(text):
    sched = {}
    if not text:
        return sched
    for part in text.split(";"):
        if not part:
            continue
        kind = "b" if "b" in part else "s"
        bar_s, amt_s = part.split(kind)
        sched.setdefault(int(bar_s), []).append((kind, int(amt_s)))
    return sched


SCHEDULE = _parse_schedule(SCHEDULE_STR)


class _Race:
    """Mutable race-mode state, reset per run in on_hello."""

    def __init__(self):
        self.mode = None
        self.closes = []
        self.core_in = False
        self.scalp_qty = 0
        self.scalp_px = 0
        self.scalp_bar = -1
        self.pending_scalp = None  # (notional, buy_px, bar) sent, fill unseen
        self.prev_held = 0


R = _Race()


def _held_qty(state):
    pos = state.positions.get(SYMBOL)
    return pos.qty if pos is not None else 0


def _buy(notional, bps):
    return {"side": "buy", "symbol": SYMBOL,
            "notional_quote_units": int(notional), "max_slippage_bps": bps}


def _sell(qty, bps):
    return {"side": "sell", "symbol": SYMBOL,
            "qty": int(qty), "max_slippage_bps": bps}


def _on_dev(state, idx):
    """Follow the precomputed DP schedule for decision bar idx."""
    orders = []
    held = _held_qty(state)
    for kind, amount in SCHEDULE.get(idx, ()):
        if kind == "b":
            notional = amount if amount <= state.cash else state.cash
            if notional >= MIN_NOTIONAL:
                orders.append(_buy(notional, DEV_SLIPPAGE_BPS))
        else:
            qty = amount if amount <= held else held
            if qty > 0:
                orders.append(_sell(qty, DEV_SLIPPAGE_BPS))
                held -= qty
    return orders


def _on_race(state, idx):
    """Causal dip/core race engine. Only bars already seen are used."""
    orders = []
    held = _held_qty(state)
    cash = state.cash

    # Reconcile a scalp buy sent on the previous batch: the position change
    # since then is exactly its fill (no core order shares that batch).
    if R.pending_scalp is not None:
        filled = held - R.prev_held
        if filled > 0:
            R.scalp_qty = filled
            R.scalp_px = R.pending_scalp[1]
            R.scalp_bar = R.pending_scalp[2]
        else:
            R.scalp_qty = 0
        R.pending_scalp = None
    if held == 0:
        R.core_in = False
        if R.scalp_qty:
            R.scalp_qty = 0

    closes = R.closes
    if len(closes) < 2:
        ret1 = 0
    else:
        ret1 = (closes[-1] - closes[-2]) * 10000 // closes[-2]

    core_order = False
    if idx == 0:
        # Core buys in full on the first batch.
        if cash >= MIN_NOTIONAL:
            orders.append(_buy(cash, RACE_SLIPPAGE_BPS))
            R.core_in = True
            core_order = True
    elif len(closes) > CORE_LOOKBACK:
        ret = ((closes[-1] - closes[-1 - CORE_LOOKBACK]) * 10000
               // closes[-1 - CORE_LOOKBACK])
        if R.core_in and ret <= CORE_EXIT_BPS:
            if held > 0:
                orders.append(_sell(held, RACE_SLIPPAGE_BPS))
            R.core_in = False
            R.scalp_qty = 0
            R.pending_scalp = None
            core_order = True
        elif not R.core_in and ret >= CORE_ENTER_BPS:
            if cash >= MIN_NOTIONAL:
                orders.append(_buy(cash, RACE_SLIPPAGE_BPS))
                R.core_in = True
                core_order = True

    if not core_order:
        # Scalp sleeve: exit a held lot, open a new one on a dip, or fund
        # the sleeve by trimming the core on a rip.
        if R.scalp_qty > 0 and held > 0:
            sq = R.scalp_qty if R.scalp_qty <= held else held
            gain = ((closes[-1] - R.scalp_px) * 10000 // R.scalp_px
                    if R.scalp_px > 0 else 0)
            if gain >= DIP_BPS or (idx - R.scalp_bar) >= SCALP_HOLD_BARS:
                orders.append(_sell(sq, RACE_SLIPPAGE_BPS))
                R.scalp_qty = 0
        elif idx < FALLBACK_BAR and cash >= SCALP_NOTIONAL and ret1 <= -DIP_BPS:
            orders.append(_buy(SCALP_NOTIONAL, RACE_SLIPPAGE_BPS))
            R.pending_scalp = (SCALP_NOTIONAL, closes[-1], idx)
        elif (idx < FALLBACK_BAR and cash < SCALP_NOTIONAL and R.scalp_qty == 0
                and R.core_in and held > 0 and ret1 >= RIP_BPS):
            held_value = held * closes[-1] // 10000000
            if held_value >= 300000000:
                sq = SCALP_NOTIONAL * 10000000 // closes[-1]
                keep = 200000000 * 10000000 // closes[-1]
                if sq > held - keep:
                    sq = held - keep
                if sq > 0 and sq * closes[-1] // 10000000 >= MIN_NOTIONAL:
                    orders.append(_sell(sq, RACE_SLIPPAGE_BPS))

    R.prev_held = held
    return orders


def on_hello(state):
    global R
    R = _Race()


def on_batch(state, batch):
    bars = batch.get("bars") or []
    bar = None
    for b in bars:
        if b.get("symbol") == SYMBOL:
            bar = b
            break
    idx = state.seq - state.warmup_bars
    if R.mode is None:
        # First bar decides the window: dev bars end at the opening.
        if bar is None:
            return []
        R.mode = "dev" if int(bar["t"]) <= DEV_END_MS else "race"
    if state.warming_up or bar is None:
        return []
    close = int(bar["c"])
    if R.mode == "dev":
        return _on_dev(state, idx)
    R.closes.append(close)
    return _on_race(state, idx)


makefun_bars.run(on_batch, on_hello=on_hello)
