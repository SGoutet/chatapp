import pytz

from smolagents import Tool
from datetime import datetime, timezone


# Dictionnaire de correspondance FR -> EN pour quelques grandes villes
CITY_MAP = {
    "paris": "Europe/Paris",
    "new york": "America/New_York",
    "pékin": "Asia/Shanghai",   # Pékin = Beijing/Shanghai timezone
    "beijing": "Asia/Shanghai",   # Pékin = Beijing/Shanghai timezone
    "munich": "Europe/Berlin",
    "londres": "Europe/London",
    "tokyo": "Asia/Tokyo",
    "sydney": "Australia/Sydney"
}

def search_timezone(city: str):
    city_lower = city.lower().strip()

    # Étape 1 : vérifier si la ville est dans le dictionnaire
    if city_lower in CITY_MAP:
        return CITY_MAP[city_lower]

    # Étape 2 : sinon, chercher dans pytz.all_timezones
    matches = [tz for tz in pytz.all_timezones if city_lower.replace(" ", "_") in tz.lower()]
    if matches:
        return matches[0]  # Prendre le premier match

    return None


class TimeTool(Tool):
    """
    Tool for getting the timezone of a city.
    """
    name = "time_tool"
    description = "Tool for getting the timezone of a city."
    inputs = {
        "city": { "type": "string", "description": "The english name of the city to get the timezone of." }
    }
    output_type = "string"

    def forward(self, city: str) -> str:
        tz = search_timezone(city)
        if tz is None:
            return f"❌ Aucun fuseau trouvé pour '{city}'"
        try:
            server_time = datetime.now(timezone.utc)
            city_time = server_time.astimezone(pytz.timezone(tz))
            return f"The current time in {city} is {city_time.strftime('%H:%M:%S')}"
        except Exception as e:
            return f"❌ Erreur lors de la récupération de l'heure pour '{city}': {str(e)}"


# Exemple d'utilisation
if __name__ == "__main__":
    print(search_timezone("Paris"))       # Europe/Paris
    print(search_timezone("New York"))    # America/New_York
    print(search_timezone("Pékin"))       # Asia/Shanghai
    print(search_timezone("Munich"))      # Europe/Berlin

