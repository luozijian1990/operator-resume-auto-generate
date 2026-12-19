// Use the same registry for market counts, screening and the learning matrix.
const fs = require("node:fs");
const matcher = require("./localMatcher");
const registry = require("./data/skill-registry.json");
const { rows, profile } = JSON.parse(fs.readFileSync(0, "utf8"));
const demand = matcher.buildStructuredSkillDemand(
  rows.filter((r) => r.group),
  registry
);
const levels = matcher.buildRoadmapSkillContext(demand, profile, registry);
const screening = rows.map((row) => matcher.matchJob(row, profile, registry));
process.stdout.write(
  JSON.stringify({
    demand,
    levels,
    screening,
    definitions: registry.level_definitions,
  })
);
