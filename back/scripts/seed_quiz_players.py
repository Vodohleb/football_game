# ruff: noqa: E501
"""Curated quiz-only footballer seed.

The quiz database is independent from collectible cards. This script enables
modern stars, legends, retired footballers and players that never had an EA FC
card. Legends are created without PlayerCard or PlayerAttribute rows.

Run inside the backend container:
    python -m scripts.seed_quiz_players
Then populate local free portraits (optional, network required):
    python -m scripts.fetch_quiz_player_photos
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from datetime import date
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

import app.models  # noqa: F401  (registers ORM mappers)
from app.core.database import SessionFactory
from app.modules.games.minigames.common import normalize_text
from app.modules.games.minigames.pool import club_key
from app.modules.players.models import PlayerCareerEntry, PlayerCatalog

Career = tuple[str, str | None, str | None, int, int | None]


@dataclass(frozen=True, slots=True)
class QuizSeed:
    slug: str
    full_name: str
    nationality: str
    position: str
    career: tuple[Career, ...]
    alternative_names: tuple[str, ...] = ()
    achievements: tuple[str, ...] = ()
    is_retired: bool = False
    popularity_level: int = 4


def q(
    slug: str,
    full_name: str,
    nationality: str,
    position: str,
    career: list[Career],
    *,
    alt: tuple[str, ...] = (),
    achievements: tuple[str, ...] = (),
    retired: bool = False,
    popularity: int = 4,
) -> QuizSeed:
    return QuizSeed(
        slug=slug,
        full_name=full_name,
        nationality=nationality,
        position=position,
        career=tuple(career),
        alternative_names=alt,
        achievements=achievements,
        is_retired=retired,
        popularity_level=popularity,
    )


QUIZ_PLAYERS: tuple[QuizSeed, ...] = (
    # Modern stars
    q(
        "cristiano-ronaldo",
        "Cristiano Ronaldo",
        "Portugal",
        "ST",
        [
            ("Sporting CP", "Primeira Liga", "Portugal", 2002, 2003),
            ("Manchester United", "Premier League", "England", 2003, 2009),
            ("Real Madrid", "La Liga", "Spain", 2009, 2018),
            ("Juventus", "Serie A", "Italy", 2018, 2021),
            ("Manchester United", "Premier League", "England", 2021, 2022),
            ("Al Nassr", "Saudi Pro League", "Saudi Arabia", 2023, None),
        ],
        alt=("Cristiano Ronaldo", "CR7", "Ronaldo"),
        achievements=("5x Ballon d'Or", "Euro 2016", "5x Champions League"),
        popularity=5,
    ),
    q(
        "lionel-messi",
        "Lionel Messi",
        "Argentina",
        "RW",
        [
            ("Barcelona", "La Liga", "Spain", 2004, 2021),
            ("Paris Saint-Germain", "Ligue 1", "France", 2021, 2023),
            ("Inter Miami", "MLS", "USA", 2023, None),
        ],
        alt=("Messi", "Leo Messi"),
        achievements=("8x Ballon d'Or", "World Cup 2022", "4x Champions League"),
        popularity=5,
    ),
    q(
        "kylian-mbappe",
        "Kylian Mbappe",
        "France",
        "ST",
        [
            ("Monaco", "Ligue 1", "France", 2015, 2017),
            ("Paris Saint-Germain", "Ligue 1", "France", 2017, 2024),
            ("Real Madrid", "La Liga", "Spain", 2024, None),
        ],
        alt=("Mbappe", "Kylian Mbappe Lottin"),
        achievements=("World Cup 2018",),
        popularity=5,
    ),
    q(
        "erling-haaland",
        "Erling Haaland",
        "Norway",
        "ST",
        [
            ("Bryne", "Norwegian First Division", "Norway", 2016, 2017),
            ("Molde", "Eliteserien", "Norway", 2017, 2019),
            ("Red Bull Salzburg", "Austrian Bundesliga", "Austria", 2019, 2020),
            ("Borussia Dortmund", "Bundesliga", "Germany", 2020, 2022),
            ("Manchester City", "Premier League", "England", 2022, None),
        ],
        alt=("Haaland",),
        achievements=("Champions League 2023",),
        popularity=5,
    ),
    q(
        "neymar",
        "Neymar",
        "Brazil",
        "LW",
        [
            ("Santos", "Brasileirao", "Brazil", 2009, 2013),
            ("Barcelona", "La Liga", "Spain", 2013, 2017),
            ("Paris Saint-Germain", "Ligue 1", "France", 2017, 2023),
            ("Al Hilal", "Saudi Pro League", "Saudi Arabia", 2023, 2025),
            ("Santos", "Brasileirao", "Brazil", 2025, None),
        ],
        alt=("Neymar Jr", "Neymar da Silva Santos Junior"),
        achievements=("Champions League 2015", "Copa Libertadores 2011"),
        popularity=5,
    ),
    q(
        "mohamed-salah",
        "Mohamed Salah",
        "Egypt",
        "RW",
        [
            ("El Mokawloon", "Egyptian Premier League", "Egypt", 2010, 2012),
            ("Basel", "Swiss Super League", "Switzerland", 2012, 2014),
            ("Chelsea", "Premier League", "England", 2014, 2016),
            ("Fiorentina", "Serie A", "Italy", 2015, 2015),
            ("Roma", "Serie A", "Italy", 2015, 2017),
            ("Liverpool", "Premier League", "England", 2017, None),
        ],
        alt=("Salah", "Mo Salah"),
        achievements=("Champions League 2019", "Premier League 2020"),
        popularity=5,
    ),
    q(
        "kevin-de-bruyne",
        "Kevin De Bruyne",
        "Belgium",
        "CM",
        [
            ("Genk", "Belgian Pro League", "Belgium", 2008, 2012),
            ("Chelsea", "Premier League", "England", 2012, 2014),
            ("Werder Bremen", "Bundesliga", "Germany", 2012, 2013),
            ("Wolfsburg", "Bundesliga", "Germany", 2014, 2015),
            ("Manchester City", "Premier League", "England", 2015, 2025),
            ("Napoli", "Serie A", "Italy", 2025, None),
        ],
        alt=("De Bruyne", "KDB"),
        achievements=("6x Premier League", "Champions League 2023"),
        popularity=5,
    ),
    q(
        "luka-modric",
        "Luka Modric",
        "Croatia",
        "CM",
        [
            ("Dinamo Zagreb", "Croatian First League", "Croatia", 2003, 2008),
            ("Tottenham Hotspur", "Premier League", "England", 2008, 2012),
            ("Real Madrid", "La Liga", "Spain", 2012, 2025),
            ("AC Milan", "Serie A", "Italy", 2025, None),
        ],
        alt=("Modric",),
        achievements=("Ballon d'Or 2018", "6x Champions League"),
        popularity=4,
    ),
    q(
        "vinicius-junior",
        "Vinicius Junior",
        "Brazil",
        "LW",
        [
            ("Flamengo", "Brasileirao", "Brazil", 2017, 2018),
            ("Real Madrid", "La Liga", "Spain", 2018, None),
        ],
        alt=("Vinicius", "Vini Jr"),
        achievements=("Champions League 2022", "Champions League 2024"),
        popularity=5,
    ),
    q(
        "jude-bellingham",
        "Jude Bellingham",
        "England",
        "CM",
        [
            ("Birmingham City", "Championship", "England", 2019, 2020),
            ("Borussia Dortmund", "Bundesliga", "Germany", 2020, 2023),
            ("Real Madrid", "La Liga", "Spain", 2023, None),
        ],
        alt=("Bellingham",),
        achievements=("Champions League 2024",),
        popularity=5,
    ),
    q(
        "harry-kane",
        "Harry Kane",
        "England",
        "ST",
        [
            ("Tottenham Hotspur", "Premier League", "England", 2009, 2023),
            ("Bayern Munich", "Bundesliga", "Germany", 2023, None),
        ],
        alt=("Kane",),
        achievements=("Bundesliga 2025",),
        popularity=5,
    ),
    q(
        "robert-lewandowski",
        "Robert Lewandowski",
        "Poland",
        "ST",
        [
            ("Znicz Pruszkow", "III liga", "Poland", 2006, 2008),
            ("Lech Poznan", "Ekstraklasa", "Poland", 2008, 2010),
            ("Borussia Dortmund", "Bundesliga", "Germany", 2010, 2014),
            ("Bayern Munich", "Bundesliga", "Germany", 2014, 2022),
            ("Barcelona", "La Liga", "Spain", 2022, None),
        ],
        alt=("Lewandowski", "Lewy"),
        achievements=("Champions League 2020", "10x Bundesliga"),
        popularity=5,
    ),
    q(
        "antoine-griezmann",
        "Antoine Griezmann",
        "France",
        "CF",
        [
            ("Real Sociedad", "La Liga", "Spain", 2009, 2014),
            ("Atletico Madrid", "La Liga", "Spain", 2014, 2019),
            ("Barcelona", "La Liga", "Spain", 2019, 2021),
            ("Atletico Madrid", "La Liga", "Spain", 2021, None),
        ],
        alt=("Griezmann", "Grizou"),
        achievements=("World Cup 2018", "Europa League 2018"),
        popularity=5,
    ),
    q(
        "sergio-ramos",
        "Sergio Ramos",
        "Spain",
        "CB",
        [
            ("Sevilla", "La Liga", "Spain", 2004, 2005),
            ("Real Madrid", "La Liga", "Spain", 2005, 2021),
            ("Paris Saint-Germain", "Ligue 1", "France", 2021, 2023),
            ("Sevilla", "La Liga", "Spain", 2023, 2024),
            ("Monterrey", "Liga MX", "Mexico", 2025, None),
        ],
        alt=("Ramos",),
        achievements=("World Cup 2010", "4x Champions League"),
        popularity=5,
    ),
    q(
        "son-heung-min",
        "Son Heung-min",
        "South Korea",
        "LW",
        [
            ("Hamburg", "Bundesliga", "Germany", 2010, 2013),
            ("Bayer Leverkusen", "Bundesliga", "Germany", 2013, 2015),
            ("Tottenham Hotspur", "Premier League", "England", 2015, 2025),
            ("Los Angeles FC", "MLS", "USA", 2025, None),
        ],
        alt=("Son", "Sonny", "Heung-Min Son"),
        achievements=("Premier League Golden Boot 2022",),
        popularity=5,
    ),
    q(
        "sadio-mane",
        "Sadio Mane",
        "Senegal",
        "LW",
        [
            ("Metz", "Ligue 1", "France", 2011, 2012),
            ("Red Bull Salzburg", "Austrian Bundesliga", "Austria", 2012, 2014),
            ("Southampton", "Premier League", "England", 2014, 2016),
            ("Liverpool", "Premier League", "England", 2016, 2022),
            ("Bayern Munich", "Bundesliga", "Germany", 2022, 2023),
            ("Al Nassr", "Saudi Pro League", "Saudi Arabia", 2023, None),
        ],
        alt=("Mane",),
        achievements=("Champions League 2019", "Africa Cup of Nations 2021"),
        popularity=5,
    ),
    q(
        "riyad-mahrez",
        "Riyad Mahrez",
        "Algeria",
        "RW",
        [
            ("Le Havre", "Ligue 1", "France", 2010, 2013),
            ("Leicester City", "Premier League", "England", 2014, 2018),
            ("Manchester City", "Premier League", "England", 2018, 2023),
            ("Al Ahli", "Saudi Pro League", "Saudi Arabia", 2023, None),
        ],
        alt=("Mahrez",),
        achievements=("Premier League 2016", "Champions League 2023"),
        popularity=5,
    ),
    q(
        "victor-osimhen",
        "Victor Osimhen",
        "Nigeria",
        "ST",
        [
            ("Wolfsburg", "Bundesliga", "Germany", 2017, 2018),
            ("Charleroi", "Belgian Pro League", "Belgium", 2018, 2019),
            ("Lille", "Ligue 1", "France", 2019, 2020),
            ("Napoli", "Serie A", "Italy", 2020, 2024),
            ("Galatasaray", "Super Lig", "Turkey", 2024, None),
        ],
        alt=("Osimhen",),
        achievements=("Serie A 2023",),
        popularity=5,
    ),
    q(
        "achraf-hakimi",
        "Achraf Hakimi",
        "Morocco",
        "RB",
        [
            ("Real Madrid", "La Liga", "Spain", 2017, 2018),
            ("Borussia Dortmund", "Bundesliga", "Germany", 2018, 2020),
            ("Inter", "Serie A", "Italy", 2020, 2021),
            ("Paris Saint-Germain", "Ligue 1", "France", 2021, None),
        ],
        alt=("Hakimi",),
        achievements=("Serie A 2021", "Ligue 1 2022"),
        popularity=5,
    ),
    q(
        "alphonso-davies",
        "Alphonso Davies",
        "Canada",
        "LB",
        [
            ("Vancouver Whitecaps", "MLS", "Canada", 2016, 2018),
            ("Bayern Munich", "Bundesliga", "Germany", 2019, None),
        ],
        alt=("Davies", "Phonzie"),
        achievements=("Champions League 2020",),
        popularity=5,
    ),
    q(
        "christian-pulisic",
        "Christian Pulisic",
        "USA",
        "RW",
        [
            ("Borussia Dortmund", "Bundesliga", "Germany", 2015, 2019),
            ("Chelsea", "Premier League", "England", 2019, 2023),
            ("AC Milan", "Serie A", "Italy", 2023, None),
        ],
        alt=("Pulisic", "Captain America"),
        achievements=("Champions League 2021",),
        popularity=5,
    ),
    q(
        "karim-benzema",
        "Karim Benzema",
        "France",
        "ST",
        [
            ("Lyon", "Ligue 1", "France", 2004, 2009),
            ("Real Madrid", "La Liga", "Spain", 2009, 2023),
            ("Al Ittihad", "Saudi Pro League", "Saudi Arabia", 2023, None),
        ],
        alt=("Benzema",),
        achievements=("5x Champions League", "Ballon d'Or 2022"),
        popularity=5,
    ),
    # Legends and retired footballers
    q(
        "pele",
        "Pele",
        "Brazil",
        "ST",
        [
            ("Santos", "Brasileirao", "Brazil", 1956, 1974),
            ("New York Cosmos", "NASL", "USA", 1975, 1977),
        ],
        alt=("Pele", "Edson Arantes do Nascimento"),
        achievements=("3x World Cup", "2x Copa Libertadores"),
        retired=True,
        popularity=5,
    ),
    q(
        "diego-maradona",
        "Diego Maradona",
        "Argentina",
        "CAM",
        [
            ("Argentinos Juniors", "Primera Division", "Argentina", 1976, 1981),
            ("Boca Juniors", "Primera Division", "Argentina", 1981, 1982),
            ("Barcelona", "La Liga", "Spain", 1982, 1984),
            ("Napoli", "Serie A", "Italy", 1984, 1991),
            ("Sevilla", "La Liga", "Spain", 1992, 1993),
            ("Newell's Old Boys", "Primera Division", "Argentina", 1993, 1994),
            ("Boca Juniors", "Primera Division", "Argentina", 1995, 1997),
        ],
        alt=("Maradona", "Diego Armando Maradona"),
        achievements=("World Cup 1986",),
        retired=True,
        popularity=5,
    ),
    q(
        "zinedine-zidane",
        "Zinedine Zidane",
        "France",
        "CAM",
        [
            ("Cannes", "Ligue 1", "France", 1989, 1992),
            ("Bordeaux", "Ligue 1", "France", 1992, 1996),
            ("Juventus", "Serie A", "Italy", 1996, 2001),
            ("Real Madrid", "La Liga", "Spain", 2001, 2006),
        ],
        alt=("Zidane", "Zizou"),
        achievements=("World Cup 1998", "Euro 2000", "Ballon d'Or 1998"),
        retired=True,
        popularity=5,
    ),
    q(
        "ronaldo-nazario",
        "Ronaldo Nazario",
        "Brazil",
        "ST",
        [
            ("Cruzeiro", "Brasileirao", "Brazil", 1993, 1994),
            ("PSV", "Eredivisie", "Netherlands", 1994, 1996),
            ("Barcelona", "La Liga", "Spain", 1996, 1997),
            ("Inter", "Serie A", "Italy", 1997, 2002),
            ("Real Madrid", "La Liga", "Spain", 2002, 2007),
            ("AC Milan", "Serie A", "Italy", 2007, 2008),
            ("Corinthians", "Brasileirao", "Brazil", 2009, 2011),
        ],
        alt=("Ronaldo", "Ronaldo Nazario", "O Fenomeno"),
        achievements=("2x World Cup", "2x Ballon d'Or"),
        retired=True,
        popularity=5,
    ),
    q(
        "ronaldinho",
        "Ronaldinho",
        "Brazil",
        "LW",
        [
            ("Gremio", "Brasileirao", "Brazil", 1998, 2001),
            ("Paris Saint-Germain", "Ligue 1", "France", 2001, 2003),
            ("Barcelona", "La Liga", "Spain", 2003, 2008),
            ("AC Milan", "Serie A", "Italy", 2008, 2011),
            ("Flamengo", "Brasileirao", "Brazil", 2011, 2012),
            ("Atletico Mineiro", "Brasileirao", "Brazil", 2012, 2014),
            ("Queretaro", "Liga MX", "Mexico", 2014, 2015),
            ("Fluminense", "Brasileirao", "Brazil", 2015, 2015),
        ],
        alt=("Ronaldinho Gaucho", "R10"),
        achievements=("World Cup 2002", "Ballon d'Or 2005"),
        retired=True,
        popularity=5,
    ),
    q(
        "thierry-henry",
        "Thierry Henry",
        "France",
        "ST",
        [
            ("Monaco", "Ligue 1", "France", 1994, 1999),
            ("Juventus", "Serie A", "Italy", 1999, 1999),
            ("Arsenal", "Premier League", "England", 1999, 2007),
            ("Barcelona", "La Liga", "Spain", 2007, 2010),
            ("New York Red Bulls", "MLS", "USA", 2010, 2014),
            ("Arsenal", "Premier League", "England", 2012, 2012),
        ],
        alt=("Henry", "Titi"),
        achievements=("World Cup 1998", "Euro 2000", "2x Premier League"),
        retired=True,
        popularity=5,
    ),
    q(
        "david-beckham",
        "David Beckham",
        "England",
        "RM",
        [
            ("Manchester United", "Premier League", "England", 1992, 2003),
            ("Real Madrid", "La Liga", "Spain", 2003, 2007),
            ("LA Galaxy", "MLS", "USA", 2007, 2012),
            ("AC Milan", "Serie A", "Italy", 2009, 2010),
            ("Paris Saint-Germain", "Ligue 1", "France", 2013, 2013),
        ],
        alt=("Beckham", "Becks"),
        achievements=("6x Premier League", "Champions League 1999"),
        retired=True,
        popularity=5,
    ),
    q(
        "johan-cruyff",
        "Johan Cruyff",
        "Netherlands",
        "ST",
        [
            ("Ajax", "Eredivisie", "Netherlands", 1964, 1973),
            ("Barcelona", "La Liga", "Spain", 1973, 1978),
            ("Los Angeles Aztecs", "NASL", "USA", 1979, 1980),
            ("Washington Diplomats", "NASL", "USA", 1980, 1981),
            ("Levante", "Segunda Division", "Spain", 1981, 1981),
            ("Ajax", "Eredivisie", "Netherlands", 1981, 1983),
            ("Feyenoord", "Eredivisie", "Netherlands", 1983, 1984),
        ],
        alt=("Cruyff", "Johan Cruijff"),
        achievements=("3x Ballon d'Or", "3x European Cup"),
        retired=True,
        popularity=5,
    ),
    q(
        "franz-beckenbauer",
        "Franz Beckenbauer",
        "Germany",
        "CB",
        [
            ("Bayern Munich", "Bundesliga", "Germany", 1964, 1977),
            ("New York Cosmos", "NASL", "USA", 1977, 1980),
            ("Hamburg", "Bundesliga", "Germany", 1980, 1982),
            ("New York Cosmos", "NASL", "USA", 1983, 1983),
        ],
        alt=("Beckenbauer", "Der Kaiser"),
        achievements=("World Cup 1974", "2x Ballon d'Or"),
        retired=True,
        popularity=5,
    ),
    q(
        "paolo-maldini",
        "Paolo Maldini",
        "Italy",
        "LB",
        [("AC Milan", "Serie A", "Italy", 1984, 2009)],
        alt=("Maldini",),
        achievements=("5x Champions League", "7x Serie A"),
        retired=True,
        popularity=5,
    ),
    q(
        "andrea-pirlo",
        "Andrea Pirlo",
        "Italy",
        "CM",
        [
            ("Brescia", "Serie A", "Italy", 1995, 1998),
            ("Inter", "Serie A", "Italy", 1998, 2001),
            ("AC Milan", "Serie A", "Italy", 2001, 2011),
            ("Juventus", "Serie A", "Italy", 2011, 2015),
            ("New York City", "MLS", "USA", 2015, 2017),
        ],
        alt=("Pirlo", "L'Architetto"),
        achievements=("World Cup 2006", "2x Champions League"),
        retired=True,
        popularity=5,
    ),
    q(
        "xavi",
        "Xavi Hernandez",
        "Spain",
        "CM",
        [
            ("Barcelona", "La Liga", "Spain", 1998, 2015),
            ("Al Sadd", "Qatar Stars League", "Qatar", 2015, 2019),
        ],
        alt=("Xavi",),
        achievements=("World Cup 2010", "4x Champions League"),
        retired=True,
        popularity=5,
    ),
    q(
        "andres-iniesta",
        "Andres Iniesta",
        "Spain",
        "CM",
        [
            ("Barcelona", "La Liga", "Spain", 2002, 2018),
            ("Vissel Kobe", "J1 League", "Japan", 2018, 2023),
            ("Emirates Club", "UAE Pro League", "UAE", 2023, 2024),
        ],
        alt=("Iniesta", "Andres Iniesta Lujan"),
        achievements=("World Cup 2010", "4x Champions League"),
        retired=True,
        popularity=5,
    ),
    q(
        "iker-casillas",
        "Iker Casillas",
        "Spain",
        "GK",
        [
            ("Real Madrid", "La Liga", "Spain", 1999, 2015),
            ("Porto", "Primeira Liga", "Portugal", 2015, 2020),
        ],
        alt=("Casillas", "San Iker"),
        achievements=("World Cup 2010", "3x Champions League"),
        retired=True,
        popularity=5,
    ),
    q(
        "gianluigi-buffon",
        "Gianluigi Buffon",
        "Italy",
        "GK",
        [
            ("Parma", "Serie A", "Italy", 1995, 2001),
            ("Juventus", "Serie A", "Italy", 2001, 2018),
            ("Paris Saint-Germain", "Ligue 1", "France", 2018, 2019),
            ("Juventus", "Serie A", "Italy", 2019, 2021),
            ("Parma", "Serie B", "Italy", 2021, 2023),
        ],
        alt=("Buffon", "Gigi Buffon"),
        achievements=("World Cup 2006", "10x Serie A"),
        retired=True,
        popularity=5,
    ),
    q(
        "ruud-gullit",
        "Ruud Gullit",
        "Netherlands",
        "CAM",
        [
            ("Feyenoord", "Eredivisie", "Netherlands", 1979, 1982),
            ("PSV", "Eredivisie", "Netherlands", 1985, 1987),
            ("AC Milan", "Serie A", "Italy", 1987, 1993),
            ("Sampdoria", "Serie A", "Italy", 1993, 1994),
            ("Chelsea", "Premier League", "England", 1995, 1998),
        ],
        alt=("Gullit",),
        achievements=("Euro 1988", "Ballon d'Or 1987"),
        retired=True,
        popularity=5,
    ),
    q(
        "marco-van-basten",
        "Marco van Basten",
        "Netherlands",
        "ST",
        [
            ("Ajax", "Eredivisie", "Netherlands", 1981, 1987),
            ("AC Milan", "Serie A", "Italy", 1987, 1995),
        ],
        alt=("Van Basten",),
        achievements=("Euro 1988", "3x Ballon d'Or"),
        retired=True,
        popularity=5,
    ),
    q(
        "roberto-carlos",
        "Roberto Carlos",
        "Brazil",
        "LB",
        [
            ("Palmeiras", "Brasileirao", "Brazil", 1993, 1995),
            ("Inter", "Serie A", "Italy", 1995, 1996),
            ("Real Madrid", "La Liga", "Spain", 1996, 2007),
            ("Fenerbahce", "Super Lig", "Turkey", 2007, 2009),
            ("Corinthians", "Brasileirao", "Brazil", 2009, 2010),
            ("Anzhi Makhachkala", "Russian Premier League", "Russia", 2011, 2012),
        ],
        alt=("Roberto Carlos", "RC3"),
        achievements=("World Cup 2002", "3x Champions League"),
        retired=True,
        popularity=5,
    ),
    q(
        "francesco-totti",
        "Francesco Totti",
        "Italy",
        "CF",
        [("Roma", "Serie A", "Italy", 1992, 2017)],
        alt=("Totti", "Er Pupone"),
        achievements=("World Cup 2006", "Serie A 2001"),
        retired=True,
        popularity=5,
    ),
    q(
        "ryan-giggs",
        "Ryan Giggs",
        "Wales",
        "LM",
        [("Manchester United", "Premier League", "England", 1990, 2014)],
        alt=("Giggs",),
        achievements=("13x Premier League", "2x Champions League"),
        retired=True,
        popularity=5,
    ),
    q(
        "raul-gonzalez",
        "Raul Gonzalez",
        "Spain",
        "ST",
        [
            ("Real Madrid", "La Liga", "Spain", 1994, 2010),
            ("Schalke 04", "Bundesliga", "Germany", 2010, 2012),
            ("Al Sadd", "Qatar Stars League", "Qatar", 2012, 2014),
            ("New York Cosmos", "NASL", "USA", 2014, 2015),
        ],
        alt=("Raul", "Raul Gonzalez Blanco"),
        achievements=("3x Champions League", "6x La Liga"),
        retired=True,
        popularity=5,
    ),
    q(
        "kaka",
        "Kaka",
        "Brazil",
        "CAM",
        [
            ("Sao Paulo", "Brasileirao", "Brazil", 2001, 2003),
            ("AC Milan", "Serie A", "Italy", 2003, 2009),
            ("Real Madrid", "La Liga", "Spain", 2009, 2013),
            ("AC Milan", "Serie A", "Italy", 2013, 2014),
            ("Orlando City", "MLS", "USA", 2014, 2017),
        ],
        alt=("Kaka", "Kaká", "Ricardo Kaka"),
        achievements=("World Cup 2002", "Ballon d'Or 2007"),
        retired=True,
        popularity=5,
    ),
    q(
        "didier-drogba",
        "Didier Drogba",
        "Ivory Coast",
        "ST",
        [
            ("Le Mans", "Ligue 1", "France", 1998, 2002),
            ("Guingamp", "Ligue 1", "France", 2002, 2003),
            ("Marseille", "Ligue 1", "France", 2003, 2004),
            ("Chelsea", "Premier League", "England", 2004, 2012),
            ("Shanghai Shenhua", "Chinese Super League", "China", 2012, 2013),
            ("Galatasaray", "Super Lig", "Turkey", 2013, 2014),
            ("Chelsea", "Premier League", "England", 2014, 2015),
            ("Montreal Impact", "MLS", "Canada", 2015, 2016),
        ],
        alt=("Drogba", "The Drog"),
        achievements=("Champions League 2012", "4x Premier League"),
        retired=True,
        popularity=5,
    ),
    q(
        "samuel-etoo",
        "Samuel Eto'o",
        "Cameroon",
        "ST",
        [
            ("Real Madrid", "La Liga", "Spain", 1997, 2000),
            ("Mallorca", "La Liga", "Spain", 2000, 2004),
            ("Barcelona", "La Liga", "Spain", 2004, 2009),
            ("Inter", "Serie A", "Italy", 2009, 2011),
            ("Anzhi Makhachkala", "Russian Premier League", "Russia", 2011, 2013),
            ("Chelsea", "Premier League", "England", 2013, 2014),
            ("Everton", "Premier League", "England", 2014, 2014),
            ("Sampdoria", "Serie A", "Italy", 2015, 2015),
            ("Antalyaspor", "Super Lig", "Turkey", 2015, 2018),
        ],
        alt=("Eto'o", "Samuel Etoo"),
        achievements=("3x Champions League", "2x Africa Cup of Nations"),
        retired=True,
        popularity=5,
    ),
    q(
        "fabio-cannavaro",
        "Fabio Cannavaro",
        "Italy",
        "CB",
        [
            ("Napoli", "Serie A", "Italy", 1992, 1995),
            ("Parma", "Serie A", "Italy", 1995, 2002),
            ("Inter", "Serie A", "Italy", 2002, 2004),
            ("Juventus", "Serie A", "Italy", 2004, 2006),
            ("Real Madrid", "La Liga", "Spain", 2006, 2009),
            ("Juventus", "Serie A", "Italy", 2009, 2010),
            ("Al Ahli", "UAE Pro League", "UAE", 2010, 2011),
        ],
        alt=("Cannavaro",),
        achievements=("World Cup 2006", "Ballon d'Or 2006"),
        retired=True,
        popularity=5,
    ),
    q(
        "alessandro-nesta",
        "Alessandro Nesta",
        "Italy",
        "CB",
        [
            ("Lazio", "Serie A", "Italy", 1993, 2002),
            ("AC Milan", "Serie A", "Italy", 2002, 2012),
            ("Montreal Impact", "MLS", "Canada", 2012, 2013),
            ("Chennaiyin", "Indian Super League", "India", 2014, 2014),
        ],
        alt=("Nesta",),
        achievements=("World Cup 2006", "2x Champions League"),
        retired=True,
        popularity=4,
    ),
    q(
        "alessandro-del-piero",
        "Alessandro Del Piero",
        "Italy",
        "CF",
        [
            ("Juventus", "Serie A", "Italy", 1993, 2012),
            ("Sydney FC", "A-League", "Australia", 2012, 2014),
            ("Delhi Dynamos", "Indian Super League", "India", 2014, 2014),
        ],
        alt=("Del Piero", "Pinturicchio"),
        achievements=("World Cup 2006", "Champions League 1996"),
        retired=True,
        popularity=5,
    ),
    q(
        "steven-gerrard",
        "Steven Gerrard",
        "England",
        "CM",
        [
            ("Liverpool", "Premier League", "England", 1998, 2015),
            ("LA Galaxy", "MLS", "USA", 2015, 2016),
        ],
        alt=("Gerrard",),
        achievements=("Champions League 2005",),
        retired=True,
        popularity=5,
    ),
    q(
        "frank-lampard",
        "Frank Lampard",
        "England",
        "CM",
        [
            ("West Ham United", "Premier League", "England", 1995, 2001),
            ("Chelsea", "Premier League", "England", 2001, 2014),
            ("Manchester City", "Premier League", "England", 2014, 2015),
            ("New York City", "MLS", "USA", 2015, 2016),
        ],
        alt=("Lampard",),
        achievements=("Champions League 2012", "3x Premier League"),
        retired=True,
        popularity=5,
    ),
    q(
        "paul-scholes",
        "Paul Scholes",
        "England",
        "CM",
        [("Manchester United", "Premier League", "England", 1993, 2013)],
        alt=("Scholes",),
        achievements=("2x Champions League", "11x Premier League"),
        retired=True,
        popularity=4,
    ),
    q(
        "zlatan-ibrahimovic",
        "Zlatan Ibrahimovic",
        "Sweden",
        "ST",
        [
            ("Malmo", "Allsvenskan", "Sweden", 1999, 2001),
            ("Ajax", "Eredivisie", "Netherlands", 2001, 2004),
            ("Juventus", "Serie A", "Italy", 2004, 2006),
            ("Inter", "Serie A", "Italy", 2006, 2009),
            ("Barcelona", "La Liga", "Spain", 2009, 2010),
            ("AC Milan", "Serie A", "Italy", 2010, 2012),
            ("Paris Saint-Germain", "Ligue 1", "France", 2012, 2016),
            ("Manchester United", "Premier League", "England", 2016, 2018),
            ("LA Galaxy", "MLS", "USA", 2018, 2019),
            ("AC Milan", "Serie A", "Italy", 2020, 2023),
        ],
        alt=("Zlatan", "Ibrahimovic"),
        achievements=("4x Serie A", "4x Ligue 1"),
        retired=True,
        popularity=5,
    ),
    q(
        "gareth-bale",
        "Gareth Bale",
        "Wales",
        "RW",
        [
            ("Southampton", "Championship", "England", 2005, 2007),
            ("Tottenham Hotspur", "Premier League", "England", 2007, 2013),
            ("Real Madrid", "La Liga", "Spain", 2013, 2022),
            ("Tottenham Hotspur", "Premier League", "England", 2020, 2021),
            ("Los Angeles FC", "MLS", "USA", 2022, 2022),
        ],
        alt=("Bale",),
        achievements=("5x Champions League",),
        retired=True,
        popularity=5,
    ),
    q(
        "eden-hazard",
        "Eden Hazard",
        "Belgium",
        "LW",
        [
            ("Lille", "Ligue 1", "France", 2007, 2012),
            ("Chelsea", "Premier League", "England", 2012, 2019),
            ("Real Madrid", "La Liga", "Spain", 2019, 2023),
        ],
        alt=("Hazard",),
        achievements=("2x Premier League", "Europa League 2019"),
        retired=True,
        popularity=5,
    ),
    q(
        "carles-puyol",
        "Carles Puyol",
        "Spain",
        "CB",
        [("Barcelona", "La Liga", "Spain", 1999, 2014)],
        alt=("Puyol",),
        achievements=("World Cup 2010", "3x Champions League"),
        retired=True,
        popularity=4,
    ),
    q(
        "david-villa",
        "David Villa",
        "Spain",
        "ST",
        [
            ("Sporting Gijon", "Segunda Division", "Spain", 2001, 2003),
            ("Zaragoza", "La Liga", "Spain", 2003, 2005),
            ("Valencia", "La Liga", "Spain", 2005, 2010),
            ("Barcelona", "La Liga", "Spain", 2010, 2013),
            ("Atletico Madrid", "La Liga", "Spain", 2013, 2014),
            ("New York City", "MLS", "USA", 2014, 2018),
            ("Vissel Kobe", "J1 League", "Japan", 2018, 2019),
        ],
        alt=("Villa", "El Guaje"),
        achievements=("World Cup 2010", "Euro 2008"),
        retired=True,
        popularity=5,
    ),
    q(
        "fernando-torres",
        "Fernando Torres",
        "Spain",
        "ST",
        [
            ("Atletico Madrid", "La Liga", "Spain", 2001, 2007),
            ("Liverpool", "Premier League", "England", 2007, 2011),
            ("Chelsea", "Premier League", "England", 2011, 2014),
            ("AC Milan", "Serie A", "Italy", 2014, 2014),
            ("Atletico Madrid", "La Liga", "Spain", 2014, 2018),
            ("Sagan Tosu", "J1 League", "Japan", 2018, 2019),
        ],
        alt=("Torres", "El Nino"),
        achievements=("World Cup 2010", "Euro 2008", "Champions League 2012"),
        retired=True,
        popularity=5,
    ),
    q(
        "andriy-shevchenko",
        "Andriy Shevchenko",
        "Ukraine",
        "ST",
        [
            ("Dynamo Kyiv", "Ukrainian Premier League", "Ukraine", 1994, 1999),
            ("AC Milan", "Serie A", "Italy", 1999, 2006),
            ("Chelsea", "Premier League", "England", 2006, 2009),
            ("AC Milan", "Serie A", "Italy", 2008, 2009),
            ("Dynamo Kyiv", "Ukrainian Premier League", "Ukraine", 2009, 2012),
        ],
        alt=("Shevchenko", "Sheva"),
        achievements=("Ballon d'Or 2004", "Champions League 2003"),
        retired=True,
        popularity=5,
    ),
    q(
        "shunsuke-nakamura",
        "Shunsuke Nakamura",
        "Japan",
        "CAM",
        [
            ("Yokohama F. Marinos", "J1 League", "Japan", 1997, 2002),
            ("Reggina", "Serie A", "Italy", 2002, 2005),
            ("Celtic", "Scottish Premiership", "Scotland", 2005, 2009),
            ("Espanyol", "La Liga", "Spain", 2009, 2010),
            ("Yokohama F. Marinos", "J1 League", "Japan", 2010, 2016),
            ("Jubilo Iwata", "J1 League", "Japan", 2016, 2019),
        ],
        alt=("Nakamura",),
        achievements=("Scottish Premiership 2006", "Scottish Premiership 2007"),
        retired=True,
        popularity=4,
    ),
)


def _split_name(full_name: str) -> tuple[str | None, str | None]:
    parts = [part for part in full_name.split() if part]
    if len(parts) < 2:
        return None, None
    return " ".join(parts[:-1]), parts[-1]


def _short_name(full_name: str) -> str:
    parts = [part for part in full_name.split() if part]
    if len(parts) < 2:
        return full_name
    return f"{parts[0][0]}. {' '.join(parts[1:])}"


def _preferred(candidates: list[PlayerCatalog]) -> PlayerCatalog:
    def rank(player: PlayerCatalog) -> tuple[int, str]:
        external_id = player.external_id or ""
        if external_id.startswith("ea:"):
            return 0, external_id
        if external_id.startswith("real:"):
            return 1, external_id
        return 2, str(player.id)

    return sorted(candidates, key=rank)[0]


async def _existing_players(
    db: AsyncSession,
) -> tuple[dict[str, list[PlayerCatalog]], dict[str, tuple[str | None, str | None]]]:
    players = list((await db.execute(select(PlayerCatalog))).scalars())
    by_name: dict[str, list[PlayerCatalog]] = {}
    for player in players:
        by_name.setdefault(normalize_text(player.full_name), []).append(player)

    club_info: dict[str, tuple[str | None, str | None]] = {}
    for seed in QUIZ_PLAYERS:
        for club, league, country, _, _ in seed.career:
            club_info.setdefault(club_key(club), (league, country))
    return by_name, club_info


def _match_candidates(
    seed: QuizSeed, by_name: dict[str, list[PlayerCatalog]]
) -> list[PlayerCatalog]:
    exact = by_name.get(normalize_text(seed.full_name), [])
    candidates = list(exact)
    seen = {player.id for player in candidates}
    nationality = normalize_text(seed.nationality)
    for alternative in seed.alternative_names:
        for player in by_name.get(normalize_text(alternative), []):
            if player.id in seen:
                continue
            if normalize_text(player.nationality) != nationality:
                continue
            seen.add(player.id)
            candidates.append(player)
    return candidates


async def _has_wikipedia_career(db: AsyncSession, player_id: Any) -> bool:
    active = list(
        (
            await db.execute(
                select(PlayerCareerEntry).where(
                    PlayerCareerEntry.player_id == player_id,
                    PlayerCareerEntry.is_active.is_(True),
                    PlayerCareerEntry.team_type == "club",
                )
            )
        ).scalars()
    )
    return sum(1 for row in active if row.source == "Wikipedia") >= 2


async def _deactivate_career(
    db: AsyncSession,
    player_id: Any,
    *,
    sources: tuple[str, ...] | None = None,
) -> None:
    conditions = [
        PlayerCareerEntry.player_id == player_id,
        PlayerCareerEntry.is_active.is_(True),
    ]
    if sources is not None:
        conditions.append(PlayerCareerEntry.source.in_(sources))
    rows = (
        await db.execute(select(PlayerCareerEntry).where(*conditions))
    ).scalars()
    for row in rows:
        row.is_active = False


async def _create_career(db: AsyncSession, player: PlayerCatalog, seed: QuizSeed) -> int:
    for club, league, country, start_year, end_year in seed.career:
        db.add(
            PlayerCareerEntry(
                player_id=player.id,
                team_name=club,
                team_type="club",
                league=league,
                country=country,
                position=None,
                start_date=date(start_year, 1, 1),
                end_date=date(end_year, 12, 31) if end_year else None,
                trophies=[],
                source="curated-quiz",
                verified_at=None,
                is_active=True,
            )
        )
    await db.flush()
    return len(seed.career)


async def _enrich_league_metadata(
    db: AsyncSession,
    player_id: Any,
    club_info: dict[str, tuple[str | None, str | None]],
) -> None:
    rows = (
        await db.execute(
            select(PlayerCareerEntry).where(
                PlayerCareerEntry.player_id == player_id,
                PlayerCareerEntry.is_active.is_(True),
            )
        )
    ).scalars()
    for row in rows:
        if row.league and row.country:
            continue
        league, country = club_info.get(club_key(row.team_name), (None, None))
        if league and not row.league:
            row.league = league
        if country and not row.country:
            row.country = country


async def seed_quiz_players(db: AsyncSession) -> dict[str, int]:
    by_name, club_info = await _existing_players(db)
    created = 0
    updated = 0
    career_rows = 0

    for seed in QUIZ_PLAYERS:
        normalized = normalize_text(seed.full_name)
        candidates = _match_candidates(seed, by_name)
        if candidates:
            player = _preferred(candidates)
            updated += 1
        else:
            player = PlayerCatalog(
                external_id=f"quiz:{seed.slug}",
                full_name=seed.full_name,
                short_name=_short_name(seed.full_name),
                nationality=seed.nationality,
                primary_position=seed.position,
                secondary_positions=[],
                current_club=seed.career[-1][0],
                league=seed.career[-1][1] or "",
                data_provider="curated-quiz",
                data_status="ACTIVE",
                is_active=True,
            )
            db.add(player)
            await db.flush()
            by_name.setdefault(normalized, []).append(player)
            created += 1

        first_name, last_name = _split_name(seed.full_name)
        player.full_name = seed.full_name
        player.short_name = player.short_name or seed.full_name
        player.first_name = first_name
        player.last_name = last_name
        player.alternative_names = list(seed.alternative_names)
        player.nationality = seed.nationality
        player.primary_position = seed.position
        player.current_club = seed.career[-1][0]
        player.league = seed.career[-1][1] or ""
        player.career_start_year = seed.career[0][3]
        player.career_end_year = seed.career[-1][4] if seed.is_retired else None
        player.is_retired = seed.is_retired
        player.popularity_level = seed.popularity_level
        player.achievements = list(seed.achievements)
        player.quiz_enabled = True
        player.is_active = True
        player.data_provider = player.data_provider or "curated-quiz"
        player.data_status = "ACTIVE"
        if not player.photo_source:
            player.photo_source = (
                "EA SPORTS FC 27 player portrait"
                if player.photo_url
                else "placeholder"
            )

        for other in candidates:
            if other.id != player.id:
                other.quiz_enabled = False

        if await _has_wikipedia_career(db, player.id):
            await _deactivate_career(
                db,
                player.id,
                sources=(
                    "curated-quiz",
                    "curated-football-catalog",
                    "card-snapshot",
                    "quiz-snapshot",
                ),
            )
            await _enrich_league_metadata(db, player.id, club_info)
        else:
            await _deactivate_career(db, player.id)
            career_rows += await _create_career(db, player, seed)

    await db.commit()
    return {
        "created": created,
        "updated": updated,
        "career_rows": career_rows,
    }


async def _main() -> None:
    async with SessionFactory() as db:
        report = await seed_quiz_players(db)
    print(report)


if __name__ == "__main__":
    asyncio.run(_main())

