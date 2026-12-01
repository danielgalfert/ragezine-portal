export const SUBMISSION_CATEGORIES = [
  ["archival_found_material", "Archival / found material"],
  ["ceramics", "Ceramics"],
  ["collage", "Collage"],
  ["comics_graphic_novel", "Comics / graphic novel"],
  ["craft", "Craft"],
  ["digital_art", "Digital art"],
  ["drawing", "Drawing"],
  ["embroidery", "Embroidery"],
  ["film_video", "Film / video"],
  ["graphic_design", "Graphic design"],
  ["hybrid_experimental_writing", "Hybrid / experimental writing"],
  ["illustration", "Illustration"],
  ["installation", "Installation"],
  ["interview", "Interview"],
  ["journalism", "Journalism"],
  ["letter", "Letter"],
  ["long_form_fiction", "Long-form fiction"],
  ["manifesto", "Manifesto"],
  ["memoir", "Memoir"],
  ["mixed_media", "Mixed media"],
  ["music", "Music"],
  ["opinion_op_ed", "Opinion / op-ed"],
  ["oral_history", "Oral history"],
  ["painting", "Painting"],
  ["performance_art", "Performance art"],
  ["personal_essay", "Personal essay"],
  ["photography", "Photography"],
  ["podcast_audio_essay", "Podcast / audio essay"],
  ["poetry", "Poetry"],
  ["poster", "Poster"],
  ["printmaking", "Printmaking"],
  ["protest_art", "Protest art"],
  ["research_academic_work", "Research / academic work"],
  ["review_criticism", "Review / criticism"],
  ["satire_humour", "Satire / humour"],
  ["script_screenplay", "Script / screenplay"],
  ["sculpture", "Sculpture"],
  ["short_fiction", "Short fiction"],
  ["sound_art", "Sound art"],
  ["spoken_word", "Spoken word"],
  ["testimony", "Testimony"],
  ["textile", "Textile"],
  ["translation", "Translation"],
  ["typography", "Typography"],
];

export const PUBLIC_CATEGORY_VALUES = new Set(SUBMISSION_CATEGORIES.map(([value]) => value));

const CATEGORY_LABELS = new Map([
  ...SUBMISSION_CATEGORIES,
  ["visual_art", "Visual art"],
  ["short_form_writing", "Short form writing"],
  ["long_form_writing", "Long form writing"],
  ["other", "Other"],
]);

export function categoryLabel(value) {
  return CATEGORY_LABELS.get(value) || value?.replaceAll("_", " ") || "Uncategorized";
}

export const KNOWN_CATEGORY_VALUES = new Set(CATEGORY_LABELS.keys());
