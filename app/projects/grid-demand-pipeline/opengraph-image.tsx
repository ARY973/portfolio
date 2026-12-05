import { ogCard, OG_SIZE, OG_CONTENT_TYPE } from "../../lib/ogCard";
import { projectBySlug } from "../../lib/projects";

const project = projectBySlug("grid-demand-pipeline")!;

export const size = OG_SIZE;
export const contentType = OG_CONTENT_TYPE;
export const alt = project.title;

export default function Image() {
  return ogCard({
    eyebrow: `${project.field} · ${project.year}`,
    title: project.title,
  });
}
