/*
  universityConfig.js

  Central configuration for study note scripts and templates. Adjust the
  values here to rename folders, labels, and canonical study metadata.
*/

const universityConfig = {
  fs: {
    universityRoot: "Courses",
    parcialContainer: "Terms",
    temaContainer: "Topics",
  },
  labels: {
    subject: "Course",
    year: "Year",
    parcial: "Term",
    final: "Final",
    tema: "Topic",
    general: "General",
  },
  years: ["Year 1", "Year 2", "Year 3", "Year 4", "Year 5"],
  parciales: ["General", "Term 1", "Term 2", "Term 3", "Final"],
  // Language identifier for the default code fence in Lecture Notes.
  // Set to "" for a language-neutral block, or any valid identifier (e.g. "python", "java").
  codeLanguage: "",
  features: {
    // Exam-period grouping enabled under Courses/<Year>/<Course>/Terms/<Term N>/
    parcial: true,
  },
  schema: {
    types: {
      lecture: "lecture",
      concept: "concept",
      assignment: "assignment",
      "subject-hub": "subject-hub",
      "parcial-prep": "parcial-prep",
      general: "general",
      "university-dashboard": "university-dashboard",
    },
    // Ordered workflow stages used by the status picker and Dataview filters.
    statuses: ["raw", "draft", "in progress", "reviewed", "complete"],
    // Days until next review per recall difficulty (used by Mark Reviewed utility).
    reviewIntervals: { easy: 14, medium: 7, hard: 3, blank: 1 },
  },
};

function universityConfigScript() {
  return universityConfig;
}

module.exports = universityConfigScript;
