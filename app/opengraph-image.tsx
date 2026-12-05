import { ogCard, OG_SIZE, OG_CONTENT_TYPE } from "./lib/ogCard";

export const size = OG_SIZE;
export const contentType = OG_CONTENT_TYPE;
export const alt = "Aryan Mudhole — data analyst. Pipelines, credit risk, justice-system data.";

export default function Image() {
  return ogCard({
    eyebrow: "Data analyst · Logan, Utah",
    title: "Pipelines, models, and the decisions they were built to inform",
    note: "Seven builds, each carried past its output to the decision it was supposed to inform.",
  });
}
