import { ImageResponse } from "next/og";

/* The card a link turns into when it is shared — LinkedIn, Slack, iMessage,
   anywhere that unfurls a URL.

   Without one of these the platform shows a grey placeholder, which is what
   every link to this site did until now. It is drawn rather than uploaded so
   that it always matches the page: title, field and date come from the same
   data the page itself renders.

   Deliberately no web font. ImageResponse would have to fetch one at build
   time, and a build that depends on a third-party font request is a build
   that fails for a reason unrelated to the code. The default face is plain,
   and at this size the layout carries it. */

export const OG_SIZE = { width: 1200, height: 630 };
export const OG_CONTENT_TYPE = "image/png";

const PAPER = "#f4f5f2";
const INK = "#1a1e1c";
const INK_3 = "#6b716d";
const RULE = "#d7dad4";
const SIGNAL = "#1b4dc1";

export function ogCard({
  eyebrow,
  title,
  note,
}: {
  eyebrow?: string;
  title: string;
  note?: string;
}) {
  return new ImageResponse(
    (
      <div
        style={{
          width: "100%",
          height: "100%",
          display: "flex",
          flexDirection: "column",
          justifyContent: "space-between",
          background: PAPER,
          padding: "72px 80px",
          position: "relative",
        }}
      >
        {/* A thin signal bar, so the card is recognisable at thumbnail size */}
        <div
          style={{
            position: "absolute",
            top: 0,
            left: 0,
            /* Satori resolves a percentage width against the padded content
               box, not the canvas, so 100% here stopped 160px short. */
            width: OG_SIZE.width,
            height: 10,
            background: SIGNAL,
            display: "flex",
          }}
        />

        <div style={{ display: "flex", flexDirection: "column" }}>
          {eyebrow ? (
            <div
              style={{
                fontSize: 26,
                letterSpacing: 2,
                textTransform: "uppercase",
                color: INK_3,
                marginBottom: 26,
                display: "flex",
              }}
            >
              {eyebrow}
            </div>
          ) : null}

          <div
            style={{
              fontSize: title.length > 46 ? 68 : 82,
              lineHeight: 1.08,
              color: INK,
              letterSpacing: -1.5,
              maxWidth: 1000,
              display: "flex",
            }}
          >
            {title}
          </div>

          {note ? (
            <div
              style={{
                fontSize: 30,
                lineHeight: 1.4,
                color: INK_3,
                marginTop: 28,
                maxWidth: 880,
                display: "flex",
              }}
            >
              {note}
            </div>
          ) : null}
        </div>

        <div
          style={{
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
            borderTop: `1px solid ${RULE}`,
            paddingTop: 26,
          }}
        >
          <div style={{ fontSize: 30, color: INK, display: "flex" }}>
            Aryan Mudhole
          </div>
          <div style={{ fontSize: 26, color: INK_3, display: "flex" }}>
            portfolio-aryan-mudhole.vercel.app
          </div>
        </div>
      </div>
    ),
    OG_SIZE
  );
}
