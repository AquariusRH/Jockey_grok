"""
全域設定與 GraphQL Query 字串。
"""

from typing import List

# ---------------------------------------------------------------------------
# API
# ---------------------------------------------------------------------------
GRAPHQL_URL: str = "https://info.cld.hkjc.com/graphql/base/"

HEADERS = {
    "Content-Type": "application/json",
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/131.0.0.0 Safari/537.36"
    ),
    "Referer": "https://bet.hkjc.com/",
    "Origin": "https://bet.hkjc.com",
    "Accept": "*/*",
    "Accept-Language": "zh-TW,zh;q=0.9,en-US;q=0.8,en;q=0.7",
}

# ---------------------------------------------------------------------------
# 預設參數
# ---------------------------------------------------------------------------
DEFAULT_METHOD_LIST: List[str] = ["WIN", "PLA", "QIN", "QPL", "TRI"]
TIME_DELAY: int = 10
MAX_HISTORY_ROWS: int = 120
HIGH_MONEYFLOW_THRESHOLD: float = 500.0
HENERY_GAMMA: float = 1.18
SEASON: str = "25/26"

# ---------------------------------------------------------------------------
# GraphQL Queries（保持與官方白名單一致，勿隨意改空白）
# ---------------------------------------------------------------------------
ODDS_QUERY = """query racing($date: String, $venueCode: String, $oddsTypes: [OddsType], $raceNo: Int) {
  raceMeetings(date: $date, venueCode: $venueCode) {
    pmPools(oddsTypes: $oddsTypes, raceNo: $raceNo) {
      id
      status
      sellStatus
      oddsType
      lastUpdateTime
      guarantee
      minTicketCost
      name_en
      name_ch
      leg {
        number
        races
      }
      cWinSelections {
        composite
        name_ch
        name_en
        starters
      }
      oddsNodes {
        combString
        oddsValue
        hotFavourite
        oddsDropValue
        bankerOdds {
          combString
          oddsValue
        }
      }
    }
  }
}"""

INV_QUERY = """
query racing($date: String, $venueCode: String, $oddsTypes: [OddsType], $raceNo: Int) {
  raceMeetings(date: $date, venueCode: $venueCode) {
    totalInvestment
    poolInvs: pmPools(oddsTypes: $oddsTypes, raceNo: $raceNo) {
      id
      leg {
        number
        races
      }
      status
      sellStatus
      oddsType
      investment
      mergedPoolId
      lastUpdateTime
    }
  }
}
"""

CARD_QUERY = (
    "query racing($date: String, $venueCode: String) {\n"
    "  raceMeetings(date: $date, venueCode: $venueCode) {\n"
    "    status\n"
    "    currentNumberOfRace\n"
    "    totalInvestment\n"
    "    races {\n"
    "      no\n"
    "      status\n"
    "      runners {\n"
    "        id\n"
    "        no\n"
    "        standbyNo\n"
    "        status\n"
    "        name_ch\n"
    "        name_en\n"
    "        horse {\n"
    "          id\n"
    "          code\n"
    "        }\n"
    "        color\n"
    "        barrierDrawNumber\n"
    "        handicapWeight\n"
    "        currentWeight\n"
    "        currentRating\n"
    "        internationalRating\n"
    "        gearInfo\n"
    "        racingColorFileName\n"
    "        allowance\n"
    "        trainerPreference\n"
    "        last6run\n"
    "        saddleClothNo\n"
    "        trumpCard\n"
    "        priority\n"
    "        finalPosition\n"
    "        deadHeat\n"
    "        winOdds\n"
    "        jockey {\n"
    "          code\n"
    "          name_en\n"
    "          name_ch\n"
    "        }\n"
    "        trainer {\n"
    "          code\n"
    "          name_en\n"
    "          name_ch\n"
    "        }\n"
    "      }\n"
    "    }\n"
    "  }\n"
    "}"
)

JOCKEY_RANKING_QUERY = """query rw_GetJockeyRanking($season: String) {
  jockeyStat(season: $season) {
    code
    name_ch
    name_en
    status
    id
    isCurSsn
    season
    ssnStat {
      numFirst
      numSecond
      numThird
      numFourth
      numFifth
      numStarts
      stakeWon
      trk
      ven
    }
    dhStat {
      numFirst
      numSecond
      numThird
      numFourth
      numFifth
      numStarts
      stakeWon
      trk
      ven
    }
  }
}"""

TRAINER_RANKING_QUERY = """
query rw_GetTrainerRanking($season: String) {
  trainerStat(season: $season) {
    code
    name_ch
    name_en
    status
    id
    isCurSsn
    season
    visitingIndex
    ssnStat {
      numFirst
      numSecond
      numThird
      numFourth
      numFifth
      numStarts
      stakeWon
      trk
      ven
    }
    dhStat {
      numFirst
      numSecond
      numThird
      numFourth
      numFifth
      numStarts
      stakeWon
      trk
      ven
    }
  }
}
"""

RACE_MEETINGS_QUERY = (
    "fragment raceFragment on Race{id no status raceName_en raceName_ch postTime "
    "country_en country_ch distance wageringFieldSize go_en go_ch ratingType "
    "raceTrack{description_en description_ch}raceCourse{description_en description_ch displayCode}"
    "claCode raceClass_en raceClass_ch judgeSigns{value_en}}"
    "fragment racingBlockFragment on RaceMeeting{"
    "jpEsts:pmPools(oddsTypes:[WIN PLA TCE TRI FF QTT DT TT SixUP]filters:[\"jackpot\" \"estimatedDividend\"])"
    "{leg{number races}oddsType jackpot estimatedDividend mergedPoolId}"
    "poolInvs:pmPools(oddsTypes:[WIN PLA QIN QPL CWA CWB CWC IWN FCT TCE TRI FF QTT DBL TBL DT TT SixUP])"
    "{id leg{races}}"
    "penetrometerReadings(filters:[\"first\"]){reading readingTime}"
    "hammerReadings(filters:[\"first\"]){reading readingTime}"
    "changeHistories(filters:[\"top3\"]){type time raceNo runnerNo horseName_ch horseName_en "
    "jockeyName_ch jockeyName_en scratchHorseName_ch scratchHorseName_en handicapWeight scrResvIndicator}}"
    "query raceMeetings($date:String $venueCode:String){timeOffset{rc}"
    "activeMeetings:raceMeetings{id venueCode date status races{no postTime status wageringFieldSize}"
    "poolInvs:pmPools(oddsTypes:[WIN PLA QIN QPL CWA CWB CWC IWN FCT TCE TRI FF QTT DBL TBL DT TT SixUP]){status}}"
    "raceMeetings(date:$date venueCode:$venueCode){id status venueCode date totalNumberOfRace "
    "currentNumberOfRace dateOfWeek meetingType totalInvestment country{code namech nameen seq}"
    "races{...raceFragment runners{id no standbyNo status name_ch name_en horse{id code}color "
    "barrierDrawNumber handicapWeight currentWeight currentRating internationalRating gearInfo "
    "racingColorFileName allowance trainerPreference last6run saddleClothNo trumpCard priority "
    "finalPosition deadHeat winOdds jockey{code name_en name_ch}trainer{code name_en name_ch}}}"
    "obSt:pmPools(oddsTypes:[WIN PLA]){leg{races}oddsType comingleStatus}"
    "poolInvs:pmPools(oddsTypes:[WIN PLA QIN QPL CWA CWB CWC IWN FCT TCE TRI FF QTT DBL TBL DT TT SixUP])"
    "{id leg{number races}status sellStatus oddsType investment mergedPoolId lastUpdateTime}"
    "...racingBlockFragment pmPools(oddsTypes:[]){id}"
    "jkcInstNo:foPools(oddsTypes:[JKC]filters:[\"top\"]){instNo}"
    "tncInstNo:foPools(oddsTypes:[TNC]filters:[\"top\"]){instNo}}}"
)

TCE_QUERY = (
    "query sp4e_racing_pmPool($date:String$venueCode:String$oddsTypes:[OddsType]$raceNo:Int)"
    "{raceMeetings(date:$date venueCode:$venueCode)"
    "{pmPools(oddsTypes:$oddsTypes raceNo:$raceNo)"
    "{id status sellStatus oddsType lastUpdateTime oddsLastUpdateTime guarantee minTicketCost "
    "name_en name_ch leg{number races}cWinSelections{composite name_ch name_en starters}"
    "oddsNodes{combString oddsValue hotFavourite oddsDropValue bankerOdds{combString oddsValue}}}}}"
)
