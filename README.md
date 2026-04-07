This script find the last N<Tested for 500 matches> matches played on your ground from today:

STEPS TO GET Authorization:
1. Login to Cricheros
2. Go to My matches
3. Open Developer tools
4. Click on "Load More"
5. See for api call to - "https://api.cricheroes.in/api/v1/match/get-my-web-Matches?pagesize=30&pageno=1"
6. Find Authorization in request parameter.
7. Replace that in .env file. Also add start and end dates.
8. Run Python MyMatches.py
9. csv and json file will be generated in the same folder.
