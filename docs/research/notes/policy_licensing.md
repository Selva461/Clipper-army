# Policy, Copyright and Licensing Risks for Faceless AI-Narrated Story Channels (YouTube + Instagram), as of 15 Dec 2026

Setup assessed: AI-written original "Reddit-style" stories (not copied), Kokoro-82M TTS narration, word captions, Pexels/Pixabay backgrounds plus gameplay (Minecraft parkour recorded by others, GTA, Steep), API uploads to 3 YouTube channels from one person/laptop, creator in India.

Labels: **VERIFIED** = read on the official page during this research (quoted or closely paraphrased from that page). **VERIFIED (paraphrase)** = the official page was read, but the fetch tool returned only a paraphrase or short quotes, so the wording is not verbatim. **UNVERIFIED** = from secondary sources only (news or blogs quoting the official page), not confirmed on the official page here.

Research note: support.google.com cannot be reached by direct curl from this environment (proxy 403). Google Help pages were read through fetch/search tools. Collapsed "zippy" sections of the YouTube monetization policy page (the inauthentic and reused example lists) came back only as a paraphrase, so their exact bullet wording is marked as partly verified.

---

## 1. YouTube "inauthentic content" policy (renamed 15 Jul 2025; clarified 16 Jul 2026) and YPP review

### Takeaway
This is the biggest risk for this channel format. The official monetization policy page says content must "Not be mass-produced, generic, repetitive, or manipulative." Since 16 July 2026, YouTube splits inauthentic content into (1) Generic or Repetitive Content, (2) Unsatisfying or Off-putting Content, and (3) AI personas on sensitive topics. The separate Spam Policy now also names "Automated or synthetic mass-production", and its example is basically an AI-script story channel. AI use itself is allowed. A templated pipeline that produces near-identical videos is not monetizable, and at volume it is spam.

### Cited Findings
- **VERIFIED.** Official dated note on the monetization policy page: "**July 15, 2025:** We're making a minor update to our 'repetitious content' policy to better clarify this includes content that is repetitive or mass-produced. We are also renaming this policy from 'repetitious content' to 'inauthentic content.' This type of content has always been ineligible for monetization under our existing policies... There is no change to our reused content policy which reviews content like commentary, clips, compilations, and reaction videos." — [YouTube channel monetization policies](https://support.google.com/youtube/answer/1311392?hl=en)
- **VERIFIED.** "If you're making money on YouTube, your content should be original and 'authentic.' This means that we expect your content to: Be your original creation. If you borrow content from someone else, you need to change it significantly to make it your own. Not be mass-produced, generic, repetitive, or manipulative. It should be made for the enjoyment or education of viewers, rather than for the sole purpose of getting views." — [YouTube channel monetization policies](https://support.google.com/youtube/answer/1311392?hl=en)
- **VERIFIED. What reviewers look at:** "Since they can't check every video, our reviewers may focus on your channel's: Main theme; Most viewed videos; Newest videos; Biggest proportion of watch time; Video metadata (including titles, thumbnails, and descriptions); Channel's 'About' section... Note that our reviewers can, and may check other parts of your channel." — [YouTube channel monetization policies](https://support.google.com/youtube/answer/1311392?hl=en)
- **VERIFIED.** The page says "video" covers "Shorts, long-form videos, and live streaming." — [same page](https://support.google.com/youtube/answer/1311392?hl=en)
- **VERIFIED (paraphrase; the official page was fetched, but the tool limited quotes).** The live page has these sections:
  - **"Generic or Repetitive Content."** *Allowed:* a shared intro or outro, or a series with recurring characters, "as long as each video has a distinct storyline, focus, or concept." *Not allowed:* templated or interchangeable content, low-value repetitive content, image slideshows or scrolling text with little narrative, and "mass-produced AI content without the creator's own insight."
  - **"Unsatisfying or Off-putting Content."** *Allowed:* cohesive storylines, personal takes on popular formats, and creative use of AI. *Not allowed:* shock or disturbing themes without a narrative, emotionally manipulative templates, clips stitched together without an arc, and deceptive imagery such as fake disasters.
  - **AI personas:** an AI persona presenting as a human expert on health, legal, financial or political topics cannot be monetized.
  - The WebFetch of the official page found no "July 2026" dated note at the top; the only notes are 15 Jul 2025, 10 Mar 2025 and 3 Mar 2022.
  
  Source: [YouTube channel monetization policies](https://support.google.com/youtube/answer/1311392?hl=en)
- **UNVERIFIED (YouTube wording as quoted by Tubefilter):**
  - Generic or repetitive content is "content that looks like it's made with a template, or that may feel repetitive to viewers after watching several videos in a row from the same channel."
  - Not-allowed examples include "videos where characters are put in the same situation over and over again with the same outcome," "image slideshows, templated storylines," and "AI-generated content made with generic or unoriginal templates giving the impression of mass production without adding the creator's original, authentic insights or perspective."
  - Off-putting content is "content that relies heavily on emotionally manipulative formulas, mimics existing formats or stories to a degree that the videos feel interchangeable, or appears designed to shock or surprise viewers for the sole purpose of getting views." Its examples include "Content that repeatedly uses disturbing themes (such as violence or loss) without building a cohesive narrative."
  
  Source: [Tubefilter, 13 Jul 2026](https://www.tubefilter.com/2026/07/13/youtube-inauthentic-content-monetization-policy-update/)
- **UNVERIFIED (secondary quote):** "Similar or repetitive content with low educational value, commentary, narratives, or minimal variation across videos." — quoted from the official page by [Naive, 13 Dec 2026](https://usenaive.ai/blogs/is-youtube-banning-ai-channels)
- **UNVERIFIED (news):**
  - The clarifications "were rolled out on July 16 and impact all YouTube Partner Program members."
  - YouTube VP Trust and Safety Matt Halprin: "Any YouTube channel that has too much of any of these three types of content will not be able to monetize."
  - The first category covers "material that can be easily made with AI, computer-generated imagery (CGI), or templates, with little variation from video to video."
  
  Source: [TechCrunch, 20 Jul 2026](https://techcrunch.com/2026/07/20/youtube-clarifies-policies-around-ai-slop-and-upsetting-videos)
- **UNVERIFIED (news):** Mashable says the first category "includes channels pumping out AI-generated stories where only the character names, settings, or accompanying images change." — [Mashable, 21 Jul 2026](https://mashable.com/life/youtube-ai-slop-monetization-policy)
- **UNVERIFIED (news):** Tubefilter calls the July 2026 change "a communications fix": the rules themselves did not change. — [Tubefilter](https://www.tubefilter.com/2026/07/13/youtube-inauthentic-content-monetization-policy-update/)
- **VERIFIED. Spam Policy, item 6 (official):** "**Automated or synthetic mass-production:** Using automated tools or AI to churn out high volumes of similar content with minimal changes. While testing out new creation tools or posting a few variations of a video is ok, we don't allow use of these tools to flood our platform with repetitive content. This includes coordinated mass-production and technical manipulation to bypass filters or trick viewers. **Example:** Channels that use the exact same background music and repetitive AI generated imagery across many videos, with each video reading out an AI-generated script." — [YouTube Spam Policy](https://support.google.com/youtube/answer/2801973)
- **VERIFIED.** Spam Policy scope: "This policy applies to all types of content on YouTube, including unlisted and private content, comments, links, posts and thumbnails, and coordinated networks of channels." Consequence: "we may suspend your monetization or terminate your channel or account." — [YouTube Spam Policy](https://support.google.com/youtube/answer/2801973)
- **VERIFIED.** Spam Policy item 1: "Engagement manipulation: Repetitive or templated content aimed at artificially inflating engagement..." — [YouTube Spam Policy](https://support.google.com/youtube/answer/2801973)
- **VERIFIED (official TeamYouTube community post, 1 Oct 2026):** For Shorts recommendations, "Channels identified as primarily aggregating or re-uploading other creators' videos without significant changes will likely see less distribution within the Shorts feed... Rather than making minor technical edits or template-based changes simply to alter a video, focus on bringing your own voice, storytelling, or distinct point of view." — [Prioritizing original content on Shorts](https://support.google.com/youtube/blog/470890423?hl=en)
- **UNVERIFIED (news):** Rene Ritchie said: "If your channel was previously aggregating or re-uploading and you shift towards original content, the recommendation system will re-evaluate reach." — [Search Engine Journal, 1 Oct 2026](https://www.searchenginejournal.com/youtube-original-shorts-reposted-clips-reach/591774/)
- **VERIFIED (TeamYouTube FAQ, 2024):** "Will using AI (to generate images, to create a voiceover or audio, to create a script...) get me suspended for reused content? A: Not necessarily. Channels using AI can still be eligible for monetization, provided they follow YouTube's monetization policies." Also: "your channel may be rejected/suspended from the YouTube Partner Program." Appeals can be made "within 21 days" and are decided "within 14 days". — [FAQ: Reused Content & YPP](https://support.google.com/youtube/community-guide/271248162/faq-reused-content-youtube-s-partner-program?hl=en)
- **UNVERIFIED (news):** In January 2026, 16 large AI "slop" channels disappeared from YouTube (4.7B views, 35M subscribers combined, per Kapwing tracking). — [MilX, 1 Dec 2026](https://milx.app/en/trends/youtube-monetization-requirements-for-2026)
- **VERIFIED.** YPP changes from 1 Feb 2027:
  - New-creator entry threshold becomes "8,000 qualified watch hours in the last 365 days, or 20M qualified Shorts views in the last 90 days, in addition to still needing 1k subscribers."
  - Existing YPP members are not affected.
  - Creators must accept the updated terms in Studio by 31 Jan 2027.
  - The channel activity requirement becomes "2 long-form videos or 5 Shorts uploaded every 90 days" (or the watch-hour or Shorts-view alternatives).
  
  Source: [Changes to YouTube Partner Program terms](https://support.google.com/youtube/answer/12843009?hl=en)

### Inferences
- The Spam Policy example ("exact same background music... repetitive AI generated imagery... reading out an AI-generated script") describes the default AI story-over-gameplay pipeline almost exactly. Repetition across three channels counts against the creator twice: once as YPP inauthentic content and, at scale, as a spam / "coordinated networks of channels" Community Guidelines issue, which can lead to termination.
- Practical mitigations that map onto the official wording:
  - Vary story structure and outcome, so the same situation does not repeat with the same outcome.
  - Give each video a "distinct storyline, focus, or concept."
  - Vary music and visuals per video and per channel.
  - Write a real About section and honest metadata.
  - Make sure the "most viewed" and "newest" videos are the least templated ones, because reviewers look at those first.
  - Give each of the three channels a distinct main theme. Do not run three near-clones.
- The 1 Feb 2027 thresholds (8,000 hours or 20M Shorts views) mean channels not in YPP before 1 Feb 2027 face more than double today's bar. That argues for applying with clean, varied catalogs before that date.

### Gaps
- Exact verbatim bullet text of the expanded "Generic or Repetitive" and "Reused content" sections could not be pulled from the official page (collapsed sections; the tool returned a paraphrase). Verbatim lines rely on Tubefilter and Naive quotes.
- No official numeric threshold exists for "too much" inauthentic content.

---

## 2. YouTube reused content policy; reusing your own Shorts in long-form compilations

### Takeaway
Reused content means repurposing someone else's material without significant original contribution. It applies even with the owner's permission and is separate from copyright. AI-written original stories avoid the "readings of materials you did not create" trap; copied Reddit posts fall straight into it. Reusing your own content (clips of your own videos, compilations of your own Shorts) is generally allowed, because "Content that mainly features the uploading creator" is listed as allowed. But compilations of your own templated videos can still look repetitive, and the rule is channel-level.

### Cited Findings
- **VERIFIED (paraphrase of the official page):** *Allowed:* reuse with meaningful commentary, substantive editing or clear transformation (critical reviews, reaction videos, re-dubbed movie scenes). *Not allowed:* minimal changes to someone else's work, compilations with little narrative, and "content that is only read aloud from other sources." The page notes that permission from the original creator doesn't change this. — [YouTube channel monetization policies](https://support.google.com/youtube/answer/1311392?hl=en)
- **UNVERIFIED (official wording as quoted by secondary sources):**
  - "Reused content refers to channels that repurpose content that's already on YouTube or another online source without adding significant original commentary, substantive modifications, or educational or entertainment value."
  - "This policy applies even if you have permission from the original creator. Reused content is separate from YouTube's Copyright enforcement, which means it's not based on copyright, permission, or fair use."
  
  Source: [CreatorWarden, 29 Oct 2026](https://creatorwarden.com/guide/reused-content)
- **UNVERIFIED (official wording as quoted by secondary sources):**
  - Not monetizable: "Content that exclusively features readings of other materials you did not originally create, like text from websites or news feeds" — [Longform Studio](https://longformstudio.app/articles/reddit-stories-youtube-channel); [channelterminated.com](https://channelterminated.com/channel-types/reddit-stories)
  - Allowed: "Content that mainly features the uploading creator" — [FacelessFuel, 21 Sep 2026](https://facelessfuel.com/youtube-reused-content-policy)
- **VERIFIED (TeamYouTube FAQ):** Flagged examples include:
  - "Compilations or clips edited together with little or no narrative (examples include movies, sports, or gameplay)"
  - "Short videos compiled from other social media"
  - "Content downloaded or copied from another online source without any substantive changes"
  
  The FAQ adds that "we allow reused content if viewers can tell that there's a meaningful difference between the original video and your video." — [FAQ: Reused Content & YPP](https://support.google.com/youtube/community-guide/271248162?hl=en&msgid=318224601)
- **VERIFIED.** Shorts: "Ineligible Shorts views... Non-original Shorts, such as unedited clips from others' movies or TV shows, reuploading other creators' content from YouTube or other platform, or compilations with no original content added." Also: "Shorts over one minute in length that contain claimed content are blocked and not eligible for monetization." — [YouTube Shorts monetization policies](https://support.google.com/youtube/answer/12504220?hl=en)
- **UNVERIFIED (news):** The 1 Oct 2026 Shorts originality change targets "other creators' videos"; creators clipping their own long-form "likely won't be affected." — [Android Authority, 2 Oct 2026](https://www.androidauthority.com/youtube-shorts-promoting-original-content-reposts-3718668)

### Inferences
- Compiling your own Shorts into long-form is not "reused content" in the third-party sense. It is still judged under Generic/Repetitive: a 20-minute stack of templated Shorts adds little "distinct storyline." Add framing, new narration, or a themed arc. Also avoid uploading the same compilations on more than one of your three channels, which is duplicate content across a network.
- The gameplay background is "content you did not create" (see §9). The original story and narration are what make the video yours.

### Gaps
- No official page explicitly addresses "compilations of your own Shorts" by name.

---

## 3. YouTube spam, deceptive practices, misleading metadata, fiction presented as true

### Takeaway
Misleading metadata now sits in the Spam Policy as "Malicious clickbait." No official YouTube rule requires a "fiction" disclaimer on story channels. Fabricated "true story" framing is mainly a risk under the Unsatisfying/Off-putting category ("deceptive or misleading... narratives") and, if real people or events are depicted, under misinformation, AI-disclosure and harassment rules. A short fiction disclosure in the description or About section is cheap risk reduction.

### Cited Findings
- **VERIFIED.** "**Malicious clickbait:** Using maliciously misleading titles, thumbnails, descriptions, or imagery to trick users into clicking on a video that does not deliver what was promised. Example: Uploading a video for which the title offers a full sports match but the video shows only a clip." — [YouTube Spam Policy](https://support.google.com/youtube/answer/2801973)
- **VERIFIED.** Other Spam Policy items relevant here:
  - "Detection evasion: Technical manipulation (such as speeding up audio, heavy filters, cropping) designed to bypass abuse detection."
  - "Scraped content: Re-posting material from other websites or platforms, or other videos without adding anything of your own."
  
  Source: [YouTube Spam Policy](https://support.google.com/youtube/answer/2801973)
- **VERIFIED.** Strike mechanics: a first violation usually brings a warning; "You can take an optional policy training to allow the warning to expire after 90 days"; "If you get 3 strikes within 90 days, your channel may be terminated." — [YouTube Spam Policy](https://support.google.com/youtube/answer/2801973)
- **VERIFIED.** The Thumbnails policy prohibits "A thumbnail that misleads viewers to think they're about to view something that's not in the video," "Violent imagery that intends to shock or disgust," "Graphic or disturbing imagery with blood or gore," and "Vulgar or lewd language." — [Thumbnails policy](https://support.google.com/youtube/answer/9229980?hl=en)
- **VERIFIED.** The misinformation policy covers "Manipulated content" and "Misattributed content" that "may pose a serious risk of egregious harm," with exceptions for "educational, documentary, scientific, or artistic context." — [Misinformation policies](https://support.google.com/youtube/answer/10834785)
- **UNVERIFIED (YouTube example as quoted by Tubefilter):** off-putting content includes "Content that uses deceptive or misleading imagery or narratives, such as realistic visuals tricking viewers into believing a fake celebrity death or natural disaster has occurred." — [Tubefilter](https://www.tubefilter.com/2026/07/13/youtube-inauthentic-content-monetization-policy-update/)
- **UNVERIFIED (secondary):** Misleading metadata was restructured into "malicious clickbait" in late May / early June 2026. — [channelterminated.com](https://channelterminated.com/reasons/misleading-metadata)

### Inferences
- For fictional "AITA / revenge" stories: avoid real names, real companies and identifiable real events. Avoid "TRUE STORY" or "real Reddit post" claims in titles and thumbnails, because they are claims the video can't back up. A line such as "Stories are fictional and written for entertainment; any resemblance to real persons is coincidental" in the About section and descriptions answers the reviewer's "About section" check honestly. This is a recommendation, not an official requirement.

### Gaps
- No official YouTube page found that requires or recommends fiction disclaimers for scripted or story content.

---

## 4. YouTube altered/synthetic content disclosure (AI label)

### Takeaway
On YouTube, AI-written scripts and a non-cloned TTS narrator reading obvious fiction over gameplay generally do **not** require the "altered or synthetic content" disclosure. The trigger is *realistic* content that could be mistaken for real people, events or places, or AI music that is central to the video. Disclosure does not hurt monetization. Repeated failure to disclose when required can lead to labels, removal or YPP suspension.

### Cited Findings
- **VERIFIED (German official page, translated):**
  - Creators must disclose AI content that makes a real person appear to say or do something they didn't, alters footage of a real event or place, shows a realistic-looking scene that didn't happen, or contains music that is central to the video.
  - "Bei realistischen KI-Inhalten und starken Veränderungen ist eine Offenlegung notwendig, bei nicht realistischen oder leichten Änderungen nicht" (disclosure is needed for realistic AI content and heavy alterations, not for unrealistic or minor changes).
  - Note: "Wenn angegeben wird, dass KI-Inhalte genutzt wurden, wird dadurch weder die Zielgruppe noch die Monetarisierung der Videos eingeschränkt" (disclosure restricts neither audience nor monetization).
  
  Source: [YouTube Help (DE), Disclosing AI content](https://support.google.com/youtube/answer/14328491)
- **VERIFIED (paraphrase of the English official page):** Content that does **not** need disclosure includes:
  - unrealistic content
  - minor aesthetic edits
  - "production help, including AI-assisted scripts, outlines, thumbnails, titles, or infographics"
  - "caption creation, idea generation, and gameplay footage"
  - "cloning one's own voice for voiceovers or dubs"
  
  The page doesn't mention text-to-speech by name, and its list is non-exhaustive. Content that **does** need disclosure includes AI-generated music and making it appear someone gave advice they didn't. — [YouTube Help (EN)](https://support.google.com/youtube/answer/14328491?hl=en)
- **VERIFIED (DE page, translated):**
  - YouTube may auto-apply a label for content made with YouTube's AI tools, content with C2PA metadata, or content its systems detect as AI.
  - "Risiken der Nichtoffenlegung": creators who repeatedly fail to disclose may have content labeled manually, removed, or be excluded from YPP.
  - Labels for non-music AI audio appear in the expanded description.
  
  Source: [YouTube Help (DE)](https://support.google.com/youtube/answer/14328491)
- **VERIFIED.** The Spam Policy notes: "Creators should disclose when content is generated or meaningfully altered with AI, but this disclosure is not a free pass to violate our policies." — [YouTube Spam Policy](https://support.google.com/youtube/answer/2801973)

### Inferences
- A Kokoro voice reading a first-person "this happened to me" story over obvious gameplay is not a realistic depiction of a real person or event. On the official examples, YouTube disclosure is likely not required. Many creators still tick "Yes" (altered content) because it is free: no monetization effect. That is also the conservative path given India's IT Rules (§10) and Meta's stricter audio rule (§6).
- If AI-generated realistic video or images, or AI music central to the video, are ever added, disclosure becomes mandatory.

### Gaps
- No official YouTube statement that names "TTS narration" specifically.

---

## 5. YouTube channel termination / circumvention; multiple channels; Brand Accounts; API uploads

### Takeaway
Running 3 channels from one Google account is explicitly supported: up to 100 channels per Google account, via Brand Accounts. One AdSense for YouTube account can pay several channels; a second AdSense account under the same payee name is not allowed. The real risk is linkage: if one channel is terminated, the creator may not use or create any other channels. And "coordinated networks of channels" pushing repetitive content is spam. API uploads from unverified projects are no longer forced private (policy reversed 2 Nov 2026).

### Cited Findings
- **VERIFIED.** "You can manage up to 100 channels from one Google Account. Learn how to use Brand Accounts to manage your YouTube channels." — [Switch between channels on a Google Account](https://support.google.com/youtube/answer/3046356?co=GENIE.Platform%3DDesktop&hl=en)
- **VERIFIED.** "You can only have one AdSense or AdSense for YouTube account under the same payee name... Duplicate accounts will not be approved and monetization will be turned off for the associated YouTube channel." Also: "You can also monetize more than one YouTube channel using the same AdSense for YouTube account." The linked AdSense account can be changed only "once every 32 days." — [Set up AdSense for YouTube](https://support.google.com/youtube/answer/9914702)
- **VERIFIED.** "If your YouTube channel is terminated, you are prohibited from using, possessing, or creating any other YouTube channels... This applies to all of your existing channels, any new channels you create or acquire, and any channels in which you are repeatedly or prominently featured." — [Channel or account terminations](https://support.google.com/youtube/answer/2802168)
- **VERIFIED.** Termination grounds include "A single case of severe abuse (such as predatory behavior, spam, or pornography)." — [Channel or account terminations](https://support.google.com/youtube/answer/2802168)
- **VERIFIED.** The Spam Policy applies to "coordinated networks of channels" and prohibits "coordinated mass-production." — [YouTube Spam Policy](https://support.google.com/youtube/answer/2801973)
- **VERIFIED.** YouTube Data API revision history, **2 Nov 2026**: "Videos uploaded through the videos.insert method from unverified API projects are no longer restricted to private viewing mode. This change reverses the policy announced on July 28, 2020." Quota extensions still require a compliance audit. — [YouTube Data API Revision History](https://developers.google.com/youtube/data/revision_history); [Quota and Compliance Audits](https://developers.google.com/youtube/data/guides/quota_and_compliance_audits)

### Inferences
- One channel's spam termination can take down all three, because they share the owner and AdSense. Keep each channel independently compliant, and do not cross-post identical videos across them.
- API uploads are policy-neutral; YouTube judges the content, not the upload method. Uniform metadata templates across many uploads do feed the "templated" signal.

### Gaps
- No official statement on whether uploading from one IP or device to several channels is itself a signal. No evidence found that it is penalized when content is compliant.

---

## 6. Instagram / Meta: originality, recommendation limits, Account Status, AI label for AI audio

### Takeaway
Meta's rule on AI audio is stricter than YouTube's. Instagram Help explicitly lists "A reel narrated with a realistic AI-generated voiceover" as requiring the "AI content" label. Since 2 Dec 2026, unlabeled realistic AI content is made ineligible for recommendations, and repeat offenders lose recommendations account-wide. Original AI-written stories with a self-made edit count as "original" under Meta's originality guidelines. Using other people's footage with minor edits does not.

### Cited Findings
- **VERIFIED.** "Meta requires you to label content you share that has photorealistic video or realistic-sounding audio that has been digitally generated or altered, including with AI." Examples that require a label: "An audio file of two people talking," "A song created using AI-generated vocals," "**A reel narrated with a realistic AI-generated voiceover**." Also: "There may be penalties if you do not label content as required." — [Label AI content on Instagram](https://help.instagram.com/761121959519495/)
- **VERIFIED.** "We require people to disclose when they post organic content containing a photorealistic image or video, or realistic-sounding audio, that was digitally created or materially edited using AI... If a user fails to disclose content that requires disclosure and our systems detect it, the content becomes ineligible for recommendations... Users who repeatedly fail to disclose... Content across their account... may become ineligible for recommendations. Adding the required disclosure resolves content and account recommendation restrictions." — [Meta Transparency Center: Transparency for AI-Generated Media](https://transparency.meta.com/enforcement/taking-action/transparency-for-ai-generated-media)
- **VERIFIED (2 Dec 2026):**
  - "Starting today, we are rolling out changes to make unlabeled realistic AI content and, in some instances, profiles posting such content ineligible to appear in recommendations on Instagram."
  - Creators must now also label photorealistic AI images.
  - "if someone could reasonably mistake AI-generated content for a real photo, video, or audio recording, it needs a label."
  - "AI content labels are neutral and informational. Instagram does not penalize content on the basis of an AI label."
  
  Source: [Instagram for Creators: Evolving Our Approach to Labeling AI-Generated Content](https://creators.instagram.com/blog/evolving-our-approach-to-labeling-ai-generated-content?locale=en_US)
- **VERIFIED.** The Recommendations Guidelines list under "False or misleading content": "Undisclosed AI content that is photorealistic image or video content, or realistic-sounding audio, that was digitally created or materially edited using AI." They also list a category of "Content that is low-quality or associated with low-quality publishing." — [Recommendations on Instagram](https://help.instagram.com/313829416281232)
- **VERIFIED.** Original content guidelines:
  - "If your account primarily posts unoriginal reels, photos, or carousels you didn't create or edit in a material way, your account may not be seen in recommendations to new audiences... you can become eligible again when a significant percentage of your recently posted reels, photos, and carousels are considered original in a 30-day period. This is calculated on a rolling basis, and you can always check your standing in Account Status."
  - Immaterial edits include "Subtitle transcripts in the same language as the audio language," "Logos, watermarks or simply providing attribution," and "Borders that change the aspect ratio."
  
  Source: [Instagram Original Content Guidelines](https://creators.instagram.com/original-content-guidelines?_fb_noscript=1)
- **VERIFIED.** "We won't replace content if it has been changed in a significant way, for instance if it's... narrated with a new voiceover." The earlier aggregator threshold was "10 or more times in the last 30 days." — [Helping Creators Find New Audiences](https://creators.instagram.com/recommendations-and-originality)
- **VERIFIED (30 Apr 2026):** Originality protections were extended from reels to photos and carousels. "This update does not affect how we show people content from accounts they follow." Appeals go through Account Status. — [Rewarding original creators on Instagram](https://creators.instagram.com/blog/rewarding-original-creators-on-instagram?locale=en_GB)
- **VERIFIED.** In Account Status, professional accounts can "See if your content may be eligible to be recommended to people who don't follow you" and view samples of content that goes against the Recommendations Guidelines. — [Recommendation eligibility on Instagram](https://help.instagram.com/653964212890722)
- **VERIFIED. Music:** "The music available in our library is intended for personal, non-commercial use... certain business accounts and certain types of posts do not have access to the library." Alternative: Meta Sound Collection, "over 14,000 songs and sounds which are entirely royalty free... can be used for commercial purposes such as ads." — [Access to the licensed music library on Instagram](https://help.instagram.com/402084904469945)

### Inferences
- Toggle "AI label" on every Instagram reel that uses Kokoro narration, because Kokoro voices are realistic-sounding. The label is neutral, while an unlabeled reel loses recommendations once detected.
- Use a Creator account, not a Business account, if the licensed music library is wanted. Or use Meta Sound Collection or the reel's own background track.
- Each reel's same-language word captions are explicitly "immaterial edits." Originality has to come from the story and narration, not the captions. Using someone else's parkour video (§9) as the main visual is a risk under "content you didn't produce or film."

### Gaps
- No official statement on how Meta treats AI voices that are clearly robotic (non-"realistic"). Kokoro is generally natural-sounding, so the label is the safer default.

---

## 7. Licensing: Kokoro-82M, Pexels, Pixabay

### Takeaway
Kokoro-82M is Apache-2.0 and its authors explicitly welcome commercial deployment. No per-voice restriction is stated. Pexels and Pixabay allow free commercial use in monetized videos without attribution. The main restrictions: no standalone resale or redistribution, no showing identifiable people in a bad light or implying endorsement, no use in trademarks or brand names, and no misleading or deceptive use (Pixabay).

### Cited Findings
- **VERIFIED.** The Kokoro-82M Hugging Face card shows "License: apache-2.0" and says "With Apache-licensed weights, Kokoro can be deployed anywhere from production environments to personal projects... This is an Apache-licensed model, and Kokoro has been deployed in numerous projects and commercial APIs. We welcome the deployment of the model in real use cases." — [hexgrad/Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M)
- **VERIFIED.** Training data: "Kokoro was trained exclusively on permissive/non-copyrighted audio data... Public domain audio; Audio licensed under Apache, MIT, etc; Synthetic audio generated by closed TTS models from large providers... No synthetic audio from open TTS models or 'custom voice clones'". CC BY audio (Koniwa CC BY 3.0, SIWIS CC BY 4.0) was part of the v1.0 training set. — [hexgrad/Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M)
- **VERIFIED.** VOICES.md (v1.0: 8 languages, 54 voices) has no separate voice-licensing terms; the repo is labeled apache-2.0. — [VOICES.md](https://huggingface.co/hexgrad/Kokoro-82M/blob/main/VOICES.md)
- **VERIFIED. Pexels** allows: "All photos and videos on Pexels are free to use. Attribution is not required... You can modify." Pexels does **not** allow:
  - "Identifiable people may not appear in a bad light or in a way that is offensive."
  - "Don't sell unaltered copies..."
  - "Don't imply endorsement of your product by people or brands on the imagery."
  - "Don't redistribute or sell the photos and videos on other stock photo or wallpaper platforms."
  - "Don't use the photos or videos as part of your trade-mark... business name."
  
  Pexels also lists the use case "Share them on social media... like Facebook, Instagram or YouTube." — [Pexels License](https://www.pexels.com/license/)
- **VERIFIED. Pixabay** allows: "Use Content for free," "without having to attribute," and "Modify or adapt Content into new works." Pixabay prohibits:
  - "sell or distribute Content... on a Standalone basis. Standalone means where no creative effort has been applied..."
  - "recognisable trademarks, logos or brands... cannot use that Content for commercial purposes in relation to goods and services"
  - "any immoral or illegal way, especially Content which features recognisable people"
  - "You cannot use Content in a misleading or deceptive way."
  - Using Content as part of a trademark or business name.
  
  It also warns: "certain Content may be subject to additional intellectual property rights... It is your responsibility to check whether you require the consent of a third party." — [Pixabay License Summary](https://pixabay.com/service/license-summary/)

### Inferences
- Apache 2.0 governs the weights and code. The audio a user generates is generally treated as the user's output, and Apache 2.0 imposes no restriction on outputs (UNVERIFIED legal interpretation). Keep a copy of the license and model version for the record.
- Stock clips with recognisable people should not be paired with narration that casts the person as a cheater, abuser or similar ("bad light" / "immoral" use). That is a real risk for drama stories. Prefer faceless b-roll or gameplay for character moments.

### Gaps
- No official Kokoro statement found that specifically addresses voice likeness or commercial use per voice.

---

## 8. Music: YouTube Audio Library, Pixabay music, NCS, Instagram

### Takeaway
The YouTube Audio Library is the only source YouTube itself calls "copyright-safe" against Content ID. Pixabay music is licensed for use but can still trigger Content ID claims, because some contributors register their tracks. NCS is free for independent creators, including monetized videos, with credit in long-form descriptions.

### Cited Findings
- **VERIFIED.** "Music and sound effects from the YouTube Audio Library are copyright-safe... If you're in the YouTube Partner Program, you can monetize videos with music and sound effects from the Audio Library. Copyright-safe music and sound effects downloaded from the Audio Library won't be claimed by a rights holder through the Content ID system... YouTube is not responsible for issues that arise from 'royalty-free' music and sound effects from YouTube channels or other music libraries." Creative Commons tracks require credit in the description. — [Use music and sound effects from the Audio Library](https://support.google.com/youtube/answer/3376882?hl=en-GB)
- **VERIFIED.** "Music that's safe to use in a Short that's less than 60 seconds may not be safe to use in a longer video." — [Tips to find safe music](https://support.google.com/youtube/answer/15577610)
- **VERIFIED.** "Even though music on Pixabay is free to use under the Pixabay Content License, some contributors or their distributors may choose to register their tracks with Content ID. This can result in automated claims even when the track is used legally." A claim "does not affect your channel standing." — [Pixabay FAQ](https://pixabay.com/service/faq/)
- **VERIFIED. NCS** grants Independent Creators "a free, non-exclusive, non-transferable and revocable permission to use NCS Music in your own videos and streams on the Platforms, as long as you credit the track." NCS prohibits:
  - "register NCS Music with a content identification system (such as YouTube Content ID)"
  - use "as the main content of a video"
  - "change NCS Music beyond cutting it to fit"
  
  It also warns: "we can't promise a video will never be claimed." — [NCS Terms](https://ncs.io/usage-policy/terms)
- **VERIFIED.** NCS usage policy: "AI content: Yes. Videos made with AI voices, scripts or visuals can use NCS music like any other video." Credit goes in the description for long videos. For TikTok, Instagram and YouTube Shorts, tag @nocopyrightsounds #ncs. (An earlier snapshot of the page said no credit was needed on Shorts or Reels; the current page asks for the tag.) — [NCS usage policy](https://ncs.io/usage-policy)
- **VERIFIED.** Ubisoft advises turning off licensed in-game music when recording, because "it may result in a copyright strike" — [Ubisoft Help](https://www.ubisoft.com/en-us/help/connectivity-and-performance/article/posting-copyrighted-ubisoft-material/000062649)

### Inferences
- Default to the YouTube Audio Library on YouTube. On Instagram, use Meta Sound Collection or the licensed library from a Creator account. Mute all in-game audio in GTA and Steep footage, since GTA radio is licensed commercial music.
- Rotate music per video. The Spam Policy example cites "exact same background music" across videos.

---

## 9. Game footage: Minecraft (incl. parkour recorded by others), GTA/Rockstar, Steep/Ubisoft

### Takeaway
- **Minecraft:** monetized videos are allowed if you add "enough of your own unique content." Mojang explicitly says you can't just overlay on "our or someone else's gameplay." Footage recorded by another creator is that creator's copyright and is not licensed by Mojang's guidelines.
- **GTA:** Rockstar/Take-Two only tolerates "non-commercial" use, defined as not making money through the footage. Monetized GTA backgrounds are outside that tolerance, though enforcement against ordinary gameplay is rarely reported.
- **Steep (Ubisoft):** monetization via YPP is explicitly allowed. Footage must be dynamic and not duplicated trailers.

### Cited Findings
- **VERIFIED. Minecraft Usage Guidelines:** "You are allowed to put footage of our game on YouTube, Twitch, or any other website and make money from them so long as:
  - All videos (in their entirety) are free to view...
  - You add enough of your own unique content to the video or stream to make it reasonable for you to make money through someone watching it, for example: You can add your own audio commentary to footage of your gameplay. You can't just include your logo, web address, or overlays on top of our or someone else's gameplay – we reserve our right to decide on if your content is unique enough...
  - You don't create and use videos or streams whose purpose is to advertise or promote products or services unrelated to Minecraft."
  
  Source: [Minecraft Usage Guidelines](https://www.minecraft.net/en-us/usage-guidelines)
- **VERIFIED.** The Minecraft guidelines also say: "Do not do anything... that makes people think that what you are sharing could be interpreted as official," include a disclaimer like "NOT AN OFFICIAL MINECRAFT [PRODUCT]... NOT APPROVED BY OR ASSOCIATED WITH MOJANG OR MICROSOFT" (in the essential guidelines for products and listings), and "Do not do anything that would harm or damage our name, brand... (for example: gambling, pornography, violence...)." Videos are permitted when they are "of you playing or using Minecraft." — [Minecraft Usage Guidelines](https://www.minecraft.net/en-us/usage-guidelines)
- **UNVERIFIED (secondary analysis):** "Mojang's permission covers you playing the game; it does not give you rights to another creator's recording... the person who recorded it can claim your video." — [AutoAIShorts, 27 Oct 2026](https://www.autoaishorts.com/blog/minecraft-parkour-background-legal). Also: a "No copyright" label "is the uploader's own statement," and uploader permission "does not change YouTube's reused content rule." — [MakeViral](https://www.makeviral.ai/tools/minecraft-parkour-video-generator)
- **VERIFIED.** Content ID eligibility excludes "video gameplay, software visuals, trailers" as typically non-exclusive. — [Qualify for Content ID](https://support.google.com/youtube/answer/1311402?hl=en)
- **VERIFIED. Rockstar (last updated 10 Jan 2025):** "Generally, Take-Two Interactive does not object to our fans using materials for non-commercial uses in a manner which does not intentionally spoil the plot for others. 'Non-commercial' means that you don't make money through the game footage you post or use the material as part of a promotion for a product or service. Take-Two Interactive reserves the right to have its copyrighted material taken down at any time." Takedown categories: pre-release footage, spoilers, in-game entertainment (TV shows and comedy in GTA) shown in isolation, encouraging cheating, and promoting mods or ports. — [Rockstar: Policy on posting copyrighted Rockstar Games material](https://support.rockstargames.com/articles/7bNaeoMFTV0iUDGhStTXvz/rockstar-games-video-policy)
- **UNVERIFIED (secondary):** Rockstar had not updated the policy for GTA VI as of mid-to-late Nov 2026. — [GTA6 Archives](https://gta6archives.com/rules/rockstar-fan-content-policy); [gta6pat.com](https://gta6pat.com/make-real-money/rockstar-video-policy)
- **VERIFIED. Ubisoft Video Policy:** "You are free to monetize your videos via the YouTube partner program and similar programs... unless your videos happen to include copyrighted music that is identified in YouTube's Content ID system... simple duplication of our official trailers, TV ads and non-dynamic in-game footage is not in keeping with the spirit of this policy... Please keep your videos focused on our games, and away from overtly controversial topics... Absolutely no racist, sexist, homophobic, or offensive content." — [Ubisoft Video Policy](https://www.ubisoft.com/legal/documents/VideoPolicy)

### Inferences
- Minecraft: record your own parkour runs (F1 hides the HUD; mute the game). Using other people's parkour downloads carries a double risk: a copyright claim or takedown from the recorder, and reused content / Instagram "unoriginal" status.
- GTA backgrounds on monetized channels are technically outside Take-Two's stated tolerance. Treat GTA as the riskiest background, and prefer Minecraft you recorded yourself, Steep, or stock footage.
- Ubisoft's "keep your videos focused on our games" line is in tension with using Steep purely as a story backdrop. It is low enforcement risk but not a clean fit.

### Gaps
- No official Mojang statement found specifically on parkour maps made by others. Map creators may have their own terms.

---

## 10. Copyright of AI-generated scripts and voices; Content ID; reuploads; India rules

### Takeaway
Under US law, purely AI-generated text and audio is not copyrightable. Prompts alone are insufficient, and the Supreme Court denied cert in Thaler on 2 Mar 2026. Human selection, arrangement and edits can be protected. So others re-uploading the videos is hard to stop for the AI parts. The video as a whole (human-edited compilation, self-recorded gameplay) may still be protectable, and YouTube's reused-content rules penalise re-uploaders. Content ID requires exclusive rights, which these channels are unlikely to qualify for; the Copyright Match Tool and takedown webform remain available. India (Feb 2026 IT Rules) puts AI-labelling duties on platforms, which in turn ask users to declare.

### Cited Findings
- **VERIFIED. US Copyright Office, Part 2 report (Jan 2025):**
  - "Copyright does not extend to purely AI-generated material, or material where there is insufficient human control over the expressive elements."
  - "Based on the functioning of current generally available technology, prompts do not alone provide sufficient control."
  - "Human authors are entitled to copyright in their works of authorship that are perceptible in AI-generated outputs, as well as the creative selection, coordination, or arrangement of material in the outputs, or creative modifications of the outputs."
  
  Source: [Copyright and AI Part 2: Copyrightability](https://copyright.gov/ai/Copyright-and-Artificial-Intelligence-Part-2-Copyrightability-Report.pdf)
- **VERIFIED.** "outputs of generative AI can be protected by copyright only where a human author has determined sufficient expressive elements... but not the mere provision of prompts." — [Copyright Office NewsNet 1060](https://www.copyright.gov/newsnet/2025/1060.html)
- **UNVERIFIED (reliable secondary):** "On March 2, 2026, the Court without comment denied an appeal in Thaler v. Perlmutter." The D.C. Circuit had held the Act "requires all eligible work to be authored in the first instance by a human being." — [National Constitution Center](https://constitutioncenter.org/blog/supreme-court-denies-artificial-intelligence-authorship-claim-for-artwork-copyright); [Norton Rose Fulbright](https://www.nortonrosefulbright.com/en-us/insights/publications/2026/03/ai-in-litigation-series-an-update-on-ai-copyright-cases-in-2026)
- **VERIFIED. Content ID:**
  - "Copyright owners must have the exclusive rights to the material that's evaluated. Common examples of items that may not be exclusive... mashups... compilations... video gameplay, software visuals, trailers... music or video that was licensed, but without exclusivity."
  - Alternatives: "The copyright complaint webform; The Copyright Match Tool."
  
  Source: [Qualify for Content ID](https://support.google.com/youtube/answer/1311402?hl=en)
- **VERIFIED.** Content ID is for owners of "exclusive rights to a substantial body of original material that is frequently uploaded." — [How Content ID works](https://support.google.com/youtube/answer/2797370?hl=en)
- **VERIFIED. India.** IT Rules rule 4(1A): a significant social media intermediary shall "(a) require users to declare whether such information is synthetically generated information; (b) deploy appropriate technical measures... to verify the accuracy of such declaration... (c)... ensure that the same is clearly and prominently displayed with an appropriate label." — [MeitY consolidated IT Rules (as on 10.02.2026)](https://www.meity.gov.in/static/uploads/2026/04/93820275c4f00a64fd82884731b6dec4.pdf)
- **VERIFIED.** The MeitY FAQ defines SGI as "audio, visual or audio-visual information which is artificially or algorithmically created... in a manner that such information appears to be real, authentic or true, and depicts or portrays any individual or event in a manner that is, or is likely to be perceived as indistinguishable from a natural person or a real-world event." — [MeitY FAQ on Amendment Rules 2026](https://www.meity.gov.in/static/uploads/2026/02/49d4c4b42fc2d3dce00e0fdcf7ed1389.pdf)
- **UNVERIFIED (secondary):**
  - The rules took effect 20 Feb 2026 (G.S.R. 120(E), notified 10 Feb 2026).
  - Text-only content is excluded.
  - Audio SGI needs a "prominently prefixed audio disclosure," applied by the platform.
  - Creators' duty arises through platform declarations.
  
  Sources: [SignUnder](https://signunder.com/law/india); [IndusDesk](https://indusdesk.com/meity/ai-generated-content); [Khaitan & Co](https://www.khaitanco.com/thought-leadership/MeitY-notifies-the-IT-Amendment-Rules-2026)
- **VERIFIED.** PIB says the rules require "clear labelling and traceable metadata for permissible AI-generated content." — [PIB, 25 Mar 2026](https://pib.gov.in/PressReleasePage.aspx?PRID=2245053&lang=1&reg=3)

### Inferences
- The protectable layer is the human contribution: story edits, structure, captions design, and the selection and arrangement of the edit. Keep drafts and edit logs as evidence.
- Re-uploaders of the videos can be hit with manual takedowns covering the compilation as a whole, but expect weaker standing for pure AI narration.
- Content ID is not realistic. Use the Copyright Match Tool, which is available to YPP channels (per YouTube's alternatives list).
- For an Indian creator: a TTS voice narrating fiction is arguably not SGI, since it doesn't depict a real individual or event as real. Answering the platforms' AI declaration truthfully ("yes, AI voice") is the low-risk path.

### Gaps
- No Indian court or Copyright Office position found on the copyrightability of AI outputs in India.

---

## 11. Brand safety: profanity and violence limits in titles and opening seconds

### Takeaway
- Strong profanity in the first 7 seconds of the video itself has been eligible for full ads since 29 Jul 2025.
- In titles and thumbnails: moderate profanity = limited ads; strong profanity = no ads.
- Profanity in most sentences = limited ads.
- Graphic game violence in the first 7 seconds or the thumbnail = no ads; graphic gaming at 8–15 seconds was clarified as eligible in Sept 2026.
- Bleeped or starred words count as "obscured" and can earn full ads.

### Cited Findings
- **VERIFIED. Advertiser-friendly guidelines, Inappropriate language:**
  - "This content can earn ad revenue: Abbreviated or obscured profanity, or words like 'hell' or 'damn' in the title, thumbnail, or video. Moderate profanity like 'bitch', 'douchebag', 'asshole', and 'shit' used frequently in the video."
  - "May earn limited or no ad revenue: Moderate profanity (like 'shit') in the title or thumbnail... Focal usage of profanity throughout a video (such as profanity used in most sentences)."
  - "Will earn no ad revenue: Stronger profanity (like f*ck) used in thumbnails or titles. Use of extreme profanity, which includes hateful language or slurs."
  - Definition: "'Obscured profanity' refers to things like bleeping or muting the word as well as covering written words with black bars, symbols, or text."
  
  Source: [Advertiser-friendly content guidelines](https://support.google.com/youtube/answer/6162278?hl=en&ref_topic=9239982)
- **VERIFIED.** Section intro: "Content that contains profanity or vulgarity at the start or throughout the majority of the video may not be suitable for advertising." — [Advertiser-friendly content guidelines](https://support.google.com/youtube/answer/6162278)
- **VERIFIED (TeamYouTube, 29 Jul 2025):** "Starting today, a video or Short that uses strong profanity in the first 7 seconds is eligible to earn full ad revenue." — [YouTube Community announcement](https://support.google.com/youtube/thread/361565353/update-to-our-advertiser-friendly-guidelines-for-profanity-in-videos?hl=en)
- **VERIFIED. Violence:**
  - "Violence in unedited video gameplay is generally acceptable for advertising, but montages where gratuitous violence is the focal point is not."
  - No ads: "Graphic game violence in the thumbnail or in the first seven seconds of the video."
  - Can earn: "unedited gameplay violence occurring after the first 7 seconds" and "Dramatized content depicting non-graphic violence or graphic violence... In the course of a larger narrative."
  
  Source: [Advertiser-friendly content guidelines](https://support.google.com/youtube/answer/6162278)
- **VERIFIED.** "Updates (September 2026): ...graphic gaming content in the first eight to fifteen seconds will earn ad revenue. Content featuring graphic gaming content in the first seven seconds will continue to be ineligible." November 2026: changes to hateful/derogatory guidelines on critiquing ideologies. — [Upcoming and recent ad guideline updates](https://support.google.com/youtube/answer/9725604)
- **VERIFIED.** "On Shorts, only views of content that follow our advertiser-friendly guidelines will be eligible for revenue sharing." — [Shorts monetization policies](https://support.google.com/youtube/answer/12504220?hl=en)

### Inferences
- For drama stories: keep titles and thumbnails free of spelled-out profanity (use "f***" or "WTF"). Avoid GTA kill or gore clips in the first 7 seconds and in thumbnails. Avoid wall-to-wall swearing in the scripts. Treat themes of abuse or sexual content per the other AFG sections (not researched in depth here).

### Gaps
- The other AFG categories (sexual content, sensitive events, shocking content) were not pulled verbatim.

---

## 12. Reddit: using posts directly vs original stories inspired by them

### Takeaway
Reddit authors keep ownership of their posts. The license they grant goes to Reddit (and its partners), not to YouTubers. Reddit's own terms bar users from commercially exploiting or making derivative works of "Content" without Reddit's written agreement. Narrating copied posts also fits YouTube's "readings of materials you did not create" example. Original AI-written stories (with no copied text or identifiable real people) avoid both problems; ideas and tropes are not copyrightable.

### Cited Findings
- **VERIFIED. Reddit User Agreement (effective 1 Jul 2026, last revised 26 May 2026):** "You retain any ownership rights you have in Your Content, but you grant Reddit the following license to use that Content: ...a worldwide, royalty-free, perpetual, irrevocable, non-exclusive, transferable, and sublicensable license... This license includes the right for us to make Your Content available for syndication, broadcast, distribution, or publication by other companies, organizations, or individuals who partner with Reddit." — [Reddit User Agreement](https://redditinc.com/policies/user-agreement)
- **VERIFIED.** §3: "Except and solely to the extent such a restriction is impermissible under applicable law, you may not, without our written agreement: license, sell, transfer, assign, distribute, host, or otherwise commercially exploit the Services or Content; modify, prepare derivative works of... any part of the Services or Content." §7 prohibits scraping "without Reddit's prior written consent." — [Reddit User Agreement](https://redditinc.com/policies/user-agreement)
- **UNVERIFIED (secondary).** In 2020, r/nosleep ran a week-long blackout protesting YouTube narrators using writers' stories without permission. — [Longform Studio](https://longformstudio.app/articles/reddit-stories-youtube-channel)
- **UNVERIFIED (YouTube wording via secondary):** Not monetizable: "Content that exclusively features readings of other materials you did not originally create." — [channelterminated.com](https://channelterminated.com/channel-types/reddit-stories)

### Inferences
- Do not paste or lightly paraphrase real Reddit posts, and do not scrape Reddit. Generate original plots, and avoid recognisable, viral real posts. Titles like "r/AITA" imply a real post and a Reddit association; "Reddit-style" framing plus fictional content is cleaner. The Reddit trademark and brand guidelines were not researched; avoid Reddit logos and UI mockups.

### Gaps
- Reddit's brand and trademark guidelines on using a Reddit-like UI or the "Reddit" name in titles were not checked.

---

## Memory / injection note
No memory was used for this task. No suspicious instructions were encountered in fetched pages.
