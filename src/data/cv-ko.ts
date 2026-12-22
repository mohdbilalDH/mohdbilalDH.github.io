// The Korean CV: the same record as cv.ts, section by section and entry by entry, in Korean.
// Publication, presentation, thesis and project titles, conference names and course names stay in
// the language they were given in (marked lang="en"), so every line stays checkable against its
// source. Names without a verified Korean form are kept in their original spelling.
import type { CvSection } from './cv';
import { entriesOf } from './cv';

const en = (s: string) => `<span lang="en">${s}</span>`;
const doi = (d: string) => `<a href="https://doi.org/${d}" lang="en">https://doi.org/${d}</a>`;

export const cvKo = {
  /** The name as it is registered, with the Latin form kept beside it. */
  name: '모드 빌랄',
  nameLatin: 'Mohd Bilal',
  eyebrow: '이력서',
  header: {
    affiliation: '한국학중앙연구원 한국학대학원, 경기도 성남',
    website: 'mohdbilaldh.github.io',
    orcidLine: 'ORCID 0009-0007-8367-4690',
    nationality: '국적: 인도',
  },
  toEnglish: 'English CV',
  download: '영문 CV 내려받기 (PDF)',
  pdfNote: '같은 이력서의 영문 PDF(A4, 4쪽):',

  sections: [
    {
      id: 'research-interests',
      title: '연구 관심 분야',
      intro: [
        '제 연구는 한국 문화사, 초국가적 교류, 디지털 인문학의 교차점에 있습니다. 특히 한국 문화가 한국 안에서, 그리고 국경을 넘어 어떻게 재현되고 수용되는지에 관심을 두고 있습니다. 주요 연구 주제는 식민지기 한국의 젠더, 연행, 인쇄 문화(기생과 잡지 매체); 한국 불교와 인도–한국 불교 교류; 한국–인도 문화 관계와 인도의 한류 수용; 현대 한국의 대중문화, 문학, 미디어; 한국의 문화유산과 유산 정책입니다. 방법론적으로는 사료 연구와 체계적 내용 분석에 디지털 방법(디지털 편집본, 프로소포그래피, 공개 연구 데이터)을 결합합니다.',
      ],
    },
    {
      id: 'education',
      title: '학력',
      items: [
        {
          when: '2024년 9월–현재',
          html: `<strong>한국학 석사과정</strong>(전공: ${en('Korean Culture and Society')}), 한국학중앙연구원 한국학대학원 글로벌한국학부, 대한민국`,
          details: [
            '2026년 8월 21일 과정 수료: 27학점, 누적 평점 4.3/4.3. 2026년 12월 8일 학위논문 심사 통과; 2027년 2월 학위 수여 예정.',
            `학위논문: ${en('“Mediated Presence: Kisaeng in Three Colonial Korean Magazines—<em>Kaebyŏk</em>, <em>Pyŏlgŏn’gon</em> and <em>Samch’ŏlli</em>, 1920–1942.”')} 지도교수: 전성호 교수.`,
            `주요 이수 과목(모두 A+): ${en('Cultural Heritage in Korea I; Economic History in Korea 1 and 2; Business History in Korea I; Bibliographical Research on Korean Studies I; Korean Classical Language for Foreigners I and II')}.`,
          ],
        },
        {
          when: '2025년 가을학기',
          html: '<strong>교환학생</strong>, 서울대학교 국제대학원. 수강 과목: 지역연구프로젝트 3(질적 연구 방법론), 3학점, 성적 A+(4.3/4.3).',
        },
        {
          when: '2023–2024',
          html: '자와할랄 네루 대학교 한국어 석사과정(한국국제교류재단 장학생); 한국학중앙연구원 대학원 장학금을 받기 위해 2024년 8월 자퇴.',
        },
        {
          when: '2020–2023',
          html: `<strong>한국어 학사(${en('B.A. (Hons.)')})</strong>, 자와할랄 네루 대학교 언어·문학·문화연구대학 한국학센터, 인도 뉴델리`,
          details: ['2023년 학위 취득. 평점 3.43/4.0(JNU의 9점 척도에서 환산; 환산 보고서는 성적증명서와 함께 첨부).'],
        },
      ],
    },
    {
      id: 'publications',
      title: '논문',
      groups: [
        {
          label: '학술지 논문',
          items: [
            {
              html: `${en('<strong>Bilal, Mohd.</strong> 2026. “Relic, Axis, and Adaptation: Selective Symbolic Preservation from the Indian Stūpa to the East Asian Pagoda.” <em>Journal of South Asian Studies</em>')} (남아시아연구) 32 (2): 147–188. ${doi('10.21587/jsas.2026.32.2.005')}. 단독 저자.`,
            },
            {
              html: en('<strong>Bilal, Mohd</strong>, and Santosh Kumar Ranjan. 2024. “Hybridizing Culture and Linguistics: A Case Study of K-Dramas’ Impact in India.” <em>The Myanmar Journal</em> 11 (1): 165–188.'),
            },
          ],
        },
        {
          label: '게재 예정',
          items: [
            {
              html: `${en('<strong>Bilal, Mohd</strong>, and Santosh Kumar Ranjan.')} 2026년 12월 게재 예정. ${en('“Korean Heritage and Cultural Programming: A Content Analysis of the Korean Cultural Centre India, 2012–2026.” <em>K-Heritage Review</em>.')}`,
            },
          ],
        },
      ],
    },
    {
      id: 'scholarships',
      title: '장학금',
      items: [
        {
          when: '2024년 9월–2026년 8월',
          html: '<strong>한국학중앙연구원 대학원 석사과정 장학금</strong>, 한국학중앙연구원: 등록금 전액, 월 생활비, 연구 지원, 한국어 교육.',
        },
        {
          when: '2023년 9월–2024년 8월',
          html: '<strong>한국국제교류재단(KF) 대학원 장학금</strong>, 2023–2024학년도(연구 주제: 한국의 기생과 인도의 데바다시).',
        },
      ],
    },
    {
      id: 'digital-humanities',
      title: '디지털인문학 프로젝트 및 연구 데이터',
      intro: ['앞의 네 프로젝트는 <a href="/" lang="en">mohdbilaldh.github.io</a>에 공개되어 있습니다. AI 지원 워크플로를 활용해 구축했습니다.'],
      style: 'list',
      items: [
        {
          html: `<strong><a href="/janghan/">長恨 ${en('(Changhan, 1927): the magazine the kisaeng made.')}</a></strong> 두 호 전체를 서로 독립된 네 가지 이본(異本)에서 재구성한 구조적 편집본입니다. 모든 기사, 필자, 장소에서 그 근거가 된 자료를 바로 확인할 수 있습니다.`,
        },
        {
          html: `<strong><a href="/projects/buddhist-bridges/">${en('Buddhist Bridges: five bridges, one silence.')}</a></strong> 300년부터 2026년까지 인도와 한국 사이의 불교 교류를 매개한, 문헌으로 확인되는 인물 43명을 사료 등급에 따라 정리한 프로소포그래피로, 고정(동결)되고 체크섬으로 검증되는 데이터셋과 인터랙티브 연표를 함께 제공합니다. 데이터셋: ${doi('10.5281/zenodo.22770860')}.`,
        },
        {
          html: `<strong><a href="/projects/hallyu-indian-press/">${en('Looking for Hallyu in the Indian Press, 2000–2026.')}</a></strong> 신문 아카이브가 보여줄 수 있는 것과 보여줄 수 없는 것을 다루는 재현 가능한 말뭉치 프로젝트입니다. 자료 조사(source audit)는 완료되었습니다.`,
        },
        {
          html: `<strong><a href="/projects/hallyu-india-events/">${en('Hallyu Events in India, 2012–2025.')}</a></strong> 네 개의 채널에서 수집한 724건의 행사를 기록한 대장으로, 각 행사를 근거의 강도에 따라 등급화하고 지도에 표시했습니다.`,
        },
        {
          html: `<strong>${en('Korean Heritage and Cultural Programming.')}</strong> 주인도한국문화원 영어·한국어 웹사이트의 모든 게시물(2012–2026년, 2,472건)에 대한 내용 분석으로, 위에 적은 게재 예정 논문의 바탕이 된 연구입니다.`,
        },
      ],
    },
    {
      id: 'research-training',
      title: '학술 연수',
      items: [
        { when: '2026년 8월', html: '제11회 RIKS 한국학 신진학자 아카데미, 고려대학교 민족문화연구원(2026년 8월 3–7일).' },
        { when: '2026년 6월–7월', html: '제20회 규장각 한국학 여름학교 및 한문 워크숍, 서울대학교 규장각한국학연구원.' },
        { when: '2023년 7월', html: '제17회 규장각 한국학 여름 워크숍, 서울대학교 규장각한국학연구원.' },
        { when: '2022년 8월', html: '제33회 한국학중앙연구원 외국인 학생 여름 프로그램, 한국학중앙연구원.' },
      ],
    },
    {
      id: 'research-methods',
      title: '연구 방법',
      style: 'list',
      items: [
        { html: '<strong>질적 연구:</strong> 질적 연구 방법론 대학원 과목, 서울대학교 국제대학원(2025년 가을학기, A+).' },
        { html: '<strong>내용 분석:</strong> 코드북에 기반한 잡지·웹 자료 코딩. 제2 코더 참여(석사 학위논문), AI 코딩에 대한 사람의 블라인드 검증(주인도한국문화원 연구).' },
        { html: '<strong>문헌·텍스트 연구:</strong> 국한문 혼용체로 된 식민지기 한국 잡지(『개벽』, 『별건곤』, 『삼천리』); 한문 독해.' },
        { html: '<strong>연구 데이터:</strong> 문서화, 지도, 공개 출판을 갖춘 구조화된 사료 등급 데이터셋(그중 하나는 DOI를 부여해 보관); AI 지원을 사용하며 그 사실을 공개함(위 프로젝트 참조).' },
      ],
    },
    {
      id: 'conference-presentations',
      title: '학술대회 발표',
      items: [
        { when: '2026년 8월', html: en('“Framing Heritage: A Digital Humanities Analysis of Indian Media Representations of BTS’s 2026 Comeback.” 2026 Global K-Culture Conference, Chungbuk National University, Cheongju, Republic of Korea.') },
        { when: '2026년 1월', html: en('“A Comparative Study on Non-Verbal Communication in India and Korea.” International Young Researchers’ Conference (IYRC 2026), New Delhi, India.') },
        { when: '2025년 12월', html: en('“Religious Market Theory and the Logic of Commercialism: Mediatization and Branding in Contemporary Korean Buddhism.” International Conference on Korean Studies “Culture, Identity, and Values in a Changing Korea”, HSE University, St. Petersburg, Russia.') },
        { when: '2025년 10월', html: en('“Cultural Diversity or Token Identity? Interrogating Hallyu’s Expansion into the Indian Market.” 2025 KIAA–ICOFIS Joint Conference, Suncheon, Republic of Korea.') },
        { when: '2025년 10월', html: en('“Sacred Landscapes, Silenced Memories: The Disappearance of Buddhism from India and Its Survival in Korea.” “30 Years of Korean Studies at Sofia University: Korea—One Peninsula, Multiple Dimensions”, Sofia University, Sofia, Bulgaria.') },
        { when: '2025년 8월', html: en('“The Role of Korean Webtoons in Informal Language Learning and Cultural Understanding in India.” Global K-Culture International Conference, Chungbuk National University, Cheongju, Republic of Korea.') },
        { when: '2025년 7월', html: en('“The Balloon War: Cross-Border Tensions on the Korean Peninsula.” SEAA–SNU Anthropology Conference “Shaping Futures: East Asia as Practice”, Seoul National University, Seoul, Republic of Korea.') },
        { when: '2025년 4월', html: en('“K-pop, Youth and Political Change: The New Face of Activism in South Korea.” NextGen Koreanist Workshop 2025, UP Korea Research Center and Yonsei University Mirae Campus (online).') },
        { when: '2025년 1월', html: en('“<em>The Vegetarian</em> by Han Kang: Environmental and Cultural Perspectives.” II International Young Researchers’ Conference (IYRC 2025), Jawaharlal Nehru University, New Delhi, India.') },
        { when: '2024년 11월', html: en('“Exploring Transculturalism in Early Korean Classics: A Study of <em>Samguk Yusa</em>.” AKS International Conference 2024 “A History of Luxury Goods Trade Network in Asia”, The Academy of Korean Studies, Seongnam, Republic of Korea.') },
        { when: '2024년 9월', html: en('“Beyond Stereotypes: Youth Realities in Korea and India.” 6th Korea–India 2030 Forum, Institute of Indian Studies, Hankuk University of Foreign Studies, Seoul, Republic of Korea.') },
        { when: '2024년 8월', html: en('“A Comparative Analysis of Kisaeng and Devadasi in Post-Colonial Korea and India.” KIRL 2024 International Conference “Inequality &amp; Social Policy in South Korea”, Yonsei University, Seoul, Republic of Korea.') },
        { when: '2024년 6월', html: en('“Historical and Contemporary Buddhist Ties between India and Korea.” International M.A. &amp; B.A. Students’ Conference “Young Korean Scholars about Korea”, HSE University, Moscow, Russia.') },
        { when: '2024년 2월', html: en('“Hallyu’s Influence on Indian Beauty Perceptions.” 3rd AAPLAB International Conference “Surface Tension: K-Art in the Hallyu Era”, Université de Montréal, Montreal, Canada.') },
        { when: '2023년 12월', html: en('“Screen to Speech: Decoding K-Dramas’ Influence on Language Learning in India.” 10th Korean Screen Culture Conference, Korean Studies Research Hub, Monash University, Melbourne, Australia.') },
        { when: '2023년 11월', html: en('“The Role of Buddhist Monks and Scholars in Promoting Public Diplomacy between India and Korea.” 2023 International Conference for Public Diplomacy, Hankuk University of Foreign Studies, Seoul, Republic of Korea.') },
        { when: '2023년 9월', html: en('“Korean Pop Culture and Its Impact on Consumer Behaviour in India.” “50th Anniversary of India–Republic of Korea Diplomatic Relations: Emerging Korean Studies Scholars’ Conference”, Centre for East Asian Studies, Jawaharlal Nehru University, New Delhi, India.') },
      ],
      outro: '논문과 발표 제목은 발표된 형태 그대로 두었습니다.',
    },
    {
      id: 'academic-employment',
      title: '학술 경력: 교육·연구·행정',
      items: [
        {
          when: '2026년 4월–현재',
          html: `<strong>연구 및 행정 보조원</strong>, ${en('Transcultural Network (TCN)')}, 대한민국 인천 강화`,
          details: ['네트워크의 학술대회와 국제 세미나 운영; 여러 프로젝트에 걸친 연구 점검(research audit) 업무 지원; 해외 회원과의 연락 조율 및 사무국 서신 업무.'],
        },
        {
          when: '2025년 3월–2026년 8월',
          html: '<strong>대학원 교육조교</strong>, 한국학중앙연구원 한국학대학원 글로벌한국학부',
          details: ['강의 행정, 학사 일정 관리, 수업 자료 준비; 학부 강연·세미나·행사의 기획과 운영; 학생 및 외부 기관과의 연락; 학술 자료와 학부 보고서의 교정 및 편집.'],
        },
        {
          when: '2024년 9월–12월',
          html: '<strong>연구보조원</strong>, 연구과제 AKSR2024-C19, 한국학중앙연구원',
          details: [`한국학중앙연구원 2024년 국제학술회의 ${en('“A History of Luxury Goods Trade Network in Asia”')} 운영: 해외 연구자, 자원봉사자, 행사 실무 조율; 발표 논문 교정 및 자료집·프로그램 준비; 출장·숙박 및 현장 운영.`],
        },
      ],
    },
    {
      id: 'mentoring',
      title: '멘토링 및 대외 활동',
      items: [
        {
          when: '2026년 7월',
          html: '<strong>국제 문화 교사 및 멘토</strong>, 교동중·고등학교, 대한민국(2026년 7월 22–23일). 인도 문화와 문화 간 소통을 주제로 한 다문화 교육 수업; 인도–한국 관계를 다루는 학생들의 비교 인문학 프로젝트 지도.',
        },
        {
          when: '2026년 7월',
          html: `<strong>국제 학생 패널</strong>, ${en('International Youth Conference – Cultural Exchange Talk Concert')}, 성남시청소년재단(2026년 7월 11일). 한국 청소년들에게 문화 차이, 문화 간 오해, 한국에서의 일상생활에 관해 이야기함.`,
        },
        {
          when: '2022년 4월–2023년 8월',
          html: `<strong>멘토</strong>, ${en('Desh Ke Mentor')} 프로그램, 인도 델리 정부. 고등교육과 진로를 결정하는 학생들을 위한 안내, 지원, 멘토링.`,
        },
      ],
    },
    {
      id: 'languages',
      title: '언어',
      items: [
        { when: '힌디어', html: '모어.' },
        { when: '영어', html: '유창; 한국학중앙연구원의 수업 언어이자 발표 논문의 집필 언어.' },
        { when: '한국어', html: `TOPIK 4급(2026년 9월); 한국어 학사(${en('B.A. (Hons.)')}); 2024년 9월부터 대한민국 거주.` },
        { when: '한문', html: '중급 독해; 서울대학교 규장각 한문 워크숍(2026).' },
      ],
    },
    {
      id: 'memberships',
      title: '학회 활동',
      intro: ['한국디지털인문학협의회(KADH); 왕립아시아학회 한국지부; 유럽한국학회(AKSE).'],
    },
    {
      id: 'other-experience',
      title: '기타 경력',
      items: [
        { when: '2026년 9월', html: `<strong>프리랜서 번역가</strong>(힌디어·영어 → 한국어), ${en('Ewha Korea')}, 넷플릭스 방송 프로젝트: 자막 번역 및 편집.` },
        { when: '2026년 8월–9월', html: `<strong>프리랜서 통역사</strong>(한국어·영어·힌디어), ${en('Otoobo Co., Ltd.')}, 넷플릭스 방송 프로젝트: 촬영 현장 통역.` },
        { when: '2025년 3월–8월', html: '<strong>K-Campus 앰배서더</strong>, 중앙일보.' },
      ],
    },
    {
      id: 'referees',
      title: '추천인',
      style: 'list',
      items: [
        { html: `<strong>전성호 교수</strong>(${en('Professor Jun Seong Ho')})<br />한국학대학원 교수<br />한국학중앙연구원, 대한민국.` },
        { html: `<strong>산토시 쿠마르 란잔 교수</strong>(${en('Professor Santosh Kumar Ranjan')})<br />한국학센터 조교수<br />자와할랄 네루 대학교, 인도 뉴델리.` },
      ],
      outro: '연락처는 요청 시 제공합니다.',
    },
  ] as CvSection[],
};

/** Guard: the Korean CV must list the same sections, in the same order, with the same number of
 *  entries in each, as the English record. */
export const mirrors = (enSections: CvSection[], koSections: CvSection[]): boolean =>
  enSections.length === koSections.length &&
  enSections.every((s, i) =>
    s.id === koSections[i].id &&
    entriesOf(s).length === entriesOf(koSections[i]).length &&
    (s.groups?.length ?? 0) === (koSections[i].groups?.length ?? 0));
