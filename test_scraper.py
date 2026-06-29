
from agents.career_scraper_agent import scrape_and_match
profile = {
    'skills': ['Python', 'Docker', 'Java'],
    'current_role': 'Software Engineer',
    'experience': '3 years'
}
result = scrape_and_match(profile)
print(result)

