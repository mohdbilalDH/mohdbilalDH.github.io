// The CV, transcribed from the master Word file (13 CV Mohd Bilal.docx, 22 December 2026) in its
// public form: the header gives email and website only, and the referees are named without their
// contact details, and the projects line says that the first four projects are published here (the
// fifth has no page yet). Otherwise wording, order, bold and italics follow the master.
// The downloadable PDF (public/files/mohd-bilal-cv.pdf) is exported from the same public copy.
// Text fields are HTML so that the master's bold (<strong>) and italics (<em>) survive.

/** One entry. `when` is the date column (or the language name); `html` is the entry's first line;
 *  `details` are the lines under it. */
export type CvItem = { when?: string; html: string; details?: string[] };

export type CvSection = {
  id: string;
  title: string;
  /** Paragraphs before the entries. */
  intro?: string[];
  /** 'dated' (default): date column and text. 'list': a bulleted list. */
  style?: 'dated' | 'list';
  items?: CvItem[];
  /** Labelled groups of entries, used instead of `items` (Publications). */
  groups?: { label: string; items: CvItem[] }[];
  /** A paragraph after the entries. */
  outro?: string;
};

const doi = (d: string) => `<a href="https://doi.org/${d}">https://doi.org/${d}</a>`;

export const cv = {
  header: {
    affiliation: 'Graduate School of Korean Studies, The Academy of Korean Studies, Seongnam, Republic of Korea',
    website: 'mohdbilaldh.github.io',
    orcidLine: 'ORCID 0009-0007-8367-4690',
    nationality: 'Nationality: Indian',
  },

  sections: [
    {
      id: 'research-interests',
      title: 'Research interests',
      intro: [
        'My research lies at the intersection of Korean cultural history, transnational exchange and digital humanities. I am particularly interested in how Korean culture is represented and received, within Korea and across borders. My work covers gender, performance and print culture in colonial Korea (kisaeng and the magazine press); Korean Buddhism and Buddhist exchange between India and Korea; Korea–India cultural relations and the reception of Hallyu in India; contemporary South Korean popular culture, literature and media; and cultural heritage and heritage policy in South Korea. Methodologically, I combine archival research and systematic content analysis with digital methods: digital editions, prosopography and open research data.',
      ],
    },
    {
      id: 'education',
      title: 'Education',
      items: [
        {
          when: 'Sept 2024–present',
          html: '<strong>M.A. in Korean Studies</strong> (major: Korean Culture and Society), Division of Global Korean Studies, Graduate School of Korean Studies, The Academy of Korean Studies (AKS), Republic of Korea',
          details: [
            'Coursework completed 21 August 2026: 27 credits, cumulative GPA 4.3/4.3. Thesis defence passed 8 December 2026; degree to be conferred in February 2027.',
            'Thesis: “Mediated Presence: Kisaeng in Three Colonial Korean Magazines—<em>Kaebyŏk</em>, <em>Pyŏlgŏn’gon</em> and <em>Samch’ŏlli</em>, 1920–1942.” Supervisor: Professor Seong Ho Jun.',
            'Selected courses (all A+): Cultural Heritage in Korea I; Economic History in Korea 1 and 2; Business History in Korea I; Bibliographical Research on Korean Studies I; Korean Classical Language for Foreigners I and II.',
          ],
        },
        {
          when: 'Fall 2025',
          html: '<strong>Exchange student</strong>, Graduate School of International Studies, Seoul National University. Course: Research Project in International Area Studies 3 (Qualitative Research Methodology), 3 credits, grade A+ (4.3/4.3).',
        },
        {
          when: '2023–2024',
          html: 'M.A. programme in Korean, Jawaharlal Nehru University (Korea Foundation scholarship); withdrew in August 2024 to take up the AKS graduate scholarship.',
        },
        {
          when: '2020–2023',
          html: '<strong>B.A. (Hons.) in Korean</strong>, Centre for Korean Studies, School of Language, Literature and Culture Studies, Jawaharlal Nehru University, New Delhi, India',
          details: [
            'Degree awarded 2023. GPA 3.43/4.0 (conversion from JNU’s nine-point scale; the conversion report is attached with the transcripts).',
          ],
        },
      ],
    },
    {
      id: 'publications',
      title: 'Publications',
      groups: [
        {
          label: 'Journal articles',
          items: [
            {
              html: `<strong>Bilal, Mohd.</strong> 2026. “Relic, Axis, and Adaptation: Selective Symbolic Preservation from the Indian Stūpa to the East Asian Pagoda.” <em>Journal of South Asian Studies</em> (<span lang="ko">남아시아연구</span>) 32 (2): 147–188. ${doi('10.21587/jsas.2026.32.2.005')}. Sole author.`,
            },
            {
              html: '<strong>Bilal, Mohd</strong>, and Santosh Kumar Ranjan. 2024. “Hybridizing Culture and Linguistics: A Case Study of K-Dramas’ Impact in India.” <em>The Myanmar Journal</em> 11 (1): 165–188.',
            },
          ],
        },
        {
          label: 'Forthcoming',
          items: [
            {
              html: '<strong>Bilal, Mohd</strong>, and Santosh Kumar Ranjan. Forthcoming, December 2026. “Korean Heritage and Cultural Programming: A Content Analysis of the Korean Cultural Centre India, 2012–2026.” <em>K-Heritage Review</em>.',
            },
          ],
        },
      ],
    },
    {
      id: 'scholarships',
      title: 'Scholarships',
      items: [
        {
          when: 'Sept 2024–Aug 2026',
          html: '<strong>AKS Graduate Scholarship for the Master’s Degree</strong>, The Academy of Korean Studies: full tuition, monthly stipend, research support and Korean language training.',
        },
        {
          when: 'Sept 2023–Aug 2024',
          html: '<strong>Korea Foundation Scholarship for Graduate Studies</strong>, 2023–2024 academic year (research topic: Korea’s kisaeng and India’s devadasi).',
        },
      ],
    },
    {
      id: 'digital-humanities',
      title: 'Digital humanities projects and research data',
      intro: ['The first four are published at <a href="/">mohdbilaldh.github.io</a>. Built with AI-assisted workflows'],
      style: 'list',
      items: [
        {
          html: '<strong><a href="/janghan/"><span lang="ko">長恨</span> (Changhan, 1927): the magazine the kisaeng made.</a></strong> A structural edition of both issues, reconstructed from four independent witnesses; every item, contributor and place opens to the evidence behind it.',
        },
        {
          html: `<strong><a href="/projects/buddhist-bridges/">Buddhist Bridges: five bridges, one silence.</a></strong> A source-graded prosopography of 43 documented mediators of Buddhist exchange between India and Korea, 300–2026, with a frozen, checksummed dataset and an interactive chronology. Dataset: ${doi('10.5281/zenodo.22770860')}.`,
        },
        {
          html: '<strong><a href="/projects/hallyu-indian-press/">Looking for Hallyu in the Indian Press, 2000–2026.</a></strong> A reproducible corpus project on what newspaper archives can and cannot show; the source audit is complete.',
        },
        {
          html: '<strong><a href="/projects/hallyu-india-events/">Hallyu Events in India, 2012–2025.</a></strong> A register of 724 documented events from four channels, each graded by its evidence and placed on a map.',
        },
        {
          html: '<strong>Korean Heritage and Cultural Programming.</strong> A content analysis of every post on the English and Korean websites of the Korean Cultural Centre India, 2012–2026 (2,472 posts); the study behind the forthcoming article listed above.',
        },
      ],
    },
    {
      id: 'research-training',
      title: 'Research training',
      items: [
        { when: 'Aug 2026', html: '11th RIKS Academy for Young Scholars of Korean Studies, Research Institute of Korean Studies, Korea University (3–7 August 2026).' },
        { when: 'June–July 2026', html: '20th Kyujanggak Korean Studies Summer School and Classical Chinese Workshop, Kyujanggak Institute for Korean Studies, Seoul National University.' },
        { when: 'July 2023', html: '17th Kyujanggak Korean Studies Summer Workshop, Kyujanggak Institute for Korean Studies, Seoul National University.' },
        { when: 'Aug 2022', html: '33rd AKS Summer Program for International Students, The Academy of Korean Studies.' },
      ],
    },
    {
      id: 'research-methods',
      title: 'Research methods',
      style: 'list',
      items: [
        { html: '<strong>Qualitative research:</strong> graduate course in qualitative research methodology, Graduate School of International Studies, Seoul National University (Fall 2025, A+).' },
        { html: '<strong>Content analysis:</strong> codebook-based coding of magazine and web sources, with a second coder (M.A. thesis) and a blind human check of AI coding (Korean Cultural Centre India study).' },
        { html: '<strong>Archival and textual research:</strong> colonial-period Korean magazines (<em>Kaebyŏk</em>, <em>Pyŏlgŏn’gon</em>, <em>Samch’ŏlli</em>) in mixed-script Korean; Classical Chinese (Hanmun) reading.' },
        { html: '<strong>Research data:</strong> structured, source-graded datasets with documentation, maps and open publication (one dataset archived with a DOI); AI assistance is used and disclosed (see the projects above).' },
      ],
    },
    {
      id: 'conference-presentations',
      title: 'Conference presentations',
      items: [
        { when: 'Aug 2026', html: '“Framing Heritage: A Digital Humanities Analysis of Indian Media Representations of BTS’s 2026 Comeback.” 2026 Global K-Culture Conference, Chungbuk National University, Cheongju, Republic of Korea.' },
        { when: 'Jan 2026', html: '“A Comparative Study on Non-Verbal Communication in India and Korea.” International Young Researchers’ Conference (IYRC 2026), New Delhi, India.' },
        { when: 'Dec 2025', html: '“Religious Market Theory and the Logic of Commercialism: Mediatization and Branding in Contemporary Korean Buddhism.” International Conference on Korean Studies “Culture, Identity, and Values in a Changing Korea”, HSE University, St. Petersburg, Russia.' },
        { when: 'Oct 2025', html: '“Cultural Diversity or Token Identity? Interrogating Hallyu’s Expansion into the Indian Market.” 2025 KIAA–ICOFIS Joint Conference, Suncheon, Republic of Korea.' },
        { when: 'Oct 2025', html: '“Sacred Landscapes, Silenced Memories: The Disappearance of Buddhism from India and Its Survival in Korea.” “30 Years of Korean Studies at Sofia University: Korea—One Peninsula, Multiple Dimensions”, Sofia University, Sofia, Bulgaria.' },
        { when: 'Aug 2025', html: '“The Role of Korean Webtoons in Informal Language Learning and Cultural Understanding in India.” Global K-Culture International Conference, Chungbuk National University, Cheongju, Republic of Korea.' },
        { when: 'July 2025', html: '“The Balloon War: Cross-Border Tensions on the Korean Peninsula.” SEAA–SNU Anthropology Conference “Shaping Futures: East Asia as Practice”, Seoul National University, Seoul, Republic of Korea.' },
        { when: 'Apr 2025', html: '“K-pop, Youth and Political Change: The New Face of Activism in South Korea.” NextGen Koreanist Workshop 2025, UP Korea Research Center and Yonsei University Mirae Campus (online).' },
        { when: 'Jan 2025', html: '“<em>The Vegetarian</em> by Han Kang: Environmental and Cultural Perspectives.” II International Young Researchers’ Conference (IYRC 2025), Jawaharlal Nehru University, New Delhi, India.' },
        { when: 'Nov 2024', html: '“Exploring Transculturalism in Early Korean Classics: A Study of <em>Samguk Yusa</em>.” AKS International Conference 2024 “A History of Luxury Goods Trade Network in Asia”, The Academy of Korean Studies, Seongnam, Republic of Korea.' },
        { when: 'Sept 2024', html: '“Beyond Stereotypes: Youth Realities in Korea and India.” 6th Korea–India 2030 Forum, Institute of Indian Studies, Hankuk University of Foreign Studies, Seoul, Republic of Korea.' },
        { when: 'Aug 2024', html: '“A Comparative Analysis of Kisaeng and Devadasi in Post-Colonial Korea and India.” KIRL 2024 International Conference “Inequality &amp; Social Policy in South Korea”, Yonsei University, Seoul, Republic of Korea.' },
        { when: 'June 2024', html: '“Historical and Contemporary Buddhist Ties between India and Korea.” International M.A. &amp; B.A. Students’ Conference “Young Korean Scholars about Korea”, HSE University, Moscow, Russia.' },
        { when: 'Feb 2024', html: '“Hallyu’s Influence on Indian Beauty Perceptions.” 3rd AAPLAB International Conference “Surface Tension: K-Art in the Hallyu Era”, Université de Montréal, Montreal, Canada.' },
        { when: 'Dec 2023', html: '“Screen to Speech: Decoding K-Dramas’ Influence on Language Learning in India.” 10th Korean Screen Culture Conference, Korean Studies Research Hub, Monash University, Melbourne, Australia.' },
        { when: 'Nov 2023', html: '“The Role of Buddhist Monks and Scholars in Promoting Public Diplomacy between India and Korea.” 2023 International Conference for Public Diplomacy, Hankuk University of Foreign Studies, Seoul, Republic of Korea.' },
        { when: 'Sept 2023', html: '“Korean Pop Culture and Its Impact on Consumer Behaviour in India.” “50th Anniversary of India–Republic of Korea Diplomatic Relations: Emerging Korean Studies Scholars’ Conference”, Centre for East Asian Studies, Jawaharlal Nehru University, New Delhi, India.' },
      ],
    },
    {
      id: 'academic-employment',
      title: 'Academic employment: teaching, research and administration',
      items: [
        {
          when: 'Apr 2026–present',
          html: '<strong>Research and Administrative Assistant</strong>, Transcultural Network (TCN), Ganghwa, Incheon, Republic of Korea',
          details: ['Organisation of the network’s conferences and international seminars; support for research audit work across projects; coordination with international members and secretariat correspondence.'],
        },
        {
          when: 'Mar 2025–Aug 2026',
          html: '<strong>Graduate Teaching Assistant</strong>, Division of Global Korean Studies, Graduate School of Korean Studies, The Academy of Korean Studies',
          details: ['Course administration, academic scheduling and preparation of teaching materials; planning and running of departmental lectures, seminars and events; liaison with students and outside institutions; proofreading and editing of academic materials and departmental reports.'],
        },
        {
          when: 'Sept–Dec 2024',
          html: '<strong>Research Assistant</strong>, research project AKSR2024-C19, The Academy of Korean Studies',
          details: ['Organisation of the AKS International Conference 2024, “A History of Luxury Goods Trade Network in Asia”: coordination of international scholars, volunteers and logistics; proofreading of papers and preparation of the proceedings and programme; travel, accommodation and on-site operations.'],
        },
      ],
    },
    {
      id: 'mentoring',
      title: 'Mentoring and public engagement',
      items: [
        {
          when: 'July 2026',
          html: '<strong>International Cultural Teacher and Mentor</strong>, Gyodong Middle and High School, Republic of Korea (22–23 July 2026). Multicultural education sessions on Indian culture and intercultural communication; guidance for students’ comparative humanities projects on India–Korea connections.',
        },
        {
          when: 'July 2026',
          html: '<strong>International Student Panellist</strong>, International Youth Conference – Cultural Exchange Talk Concert, Seongnam Youth Foundation (11 July 2026). Spoke to Korean young people about cultural differences, cross-cultural misunderstandings and everyday life in South Korea.',
        },
        {
          when: 'Apr 2022–Aug 2023',
          html: '<strong>Mentor</strong>, Desh Ke Mentor programme, Government of Delhi, India. Guidance, support and mentorship for students making decisions about higher education and careers.',
        },
      ],
    },
    {
      id: 'languages',
      title: 'Languages',
      items: [
        { when: 'Hindi', html: 'Native.' },
        { when: 'English', html: 'Fluent; language of instruction at AKS and of my publications.' },
        { when: 'Korean', html: 'TOPIK Level 4 (September 2026); B.A. (Hons.) in Korean; resident in the Republic of Korea since September 2024.' },
        { when: 'Classical Chinese', html: 'Intermediate reading (Hanmun); Kyujanggak Classical Chinese Workshop, Seoul National University (2026).' },
      ],
    },
    {
      id: 'memberships',
      title: 'Memberships',
      intro: ['Korean Association for Digital Humanities (KADH); Royal Asiatic Society Korea Branch; Association for Korean Studies in Europe (AKSE).'],
    },
    {
      id: 'other-experience',
      title: 'Other professional experience',
      items: [
        { when: 'Sept 2026', html: '<strong>Freelance Translator</strong> (Hindi and English into Korean), Ewha Korea, Netflix broadcast project: subtitle translation and editing.' },
        { when: 'Aug–Sept 2026', html: '<strong>Freelance Interpreter</strong> (Korean, English, Hindi), Otoobo Co., Ltd., Netflix broadcast project: on-set interpreting.' },
        { when: 'Mar–Aug 2025', html: '<strong>K-Campus Ambassador</strong>, <em>JoongAng Ilbo</em>.' },
      ],
    },
    {
      id: 'referees',
      title: 'Referees',
      style: 'list',
      items: [
        { html: '<strong>Professor Jun Seong Ho</strong>,<br />Professor, Graduate School of Korean Studies<br />The Academy of Korean Studies, Republic of Korea.' },
        { html: '<strong>Professor Santosh Kumar Ranjan</strong>,<br />Assistant Professor, Centre for Korean Studies<br />Jawaharlal Nehru University, New Delhi, India.' },
      ],
      outro: 'Contact details on request.',
    },
  ] as CvSection[],
};

/** Every entry in a section, groups flattened, in order. */
export const entriesOf = (s: CvSection): CvItem[] => s.groups ? s.groups.flatMap((g) => g.items) : (s.items ?? []);
