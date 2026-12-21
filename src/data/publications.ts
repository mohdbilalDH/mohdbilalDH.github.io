export type Article = {
  title: string;
  venue: string;
  coauthors?: string;
  volume?: string;
  issue?: string;
  pages?: string;
  year: number;
  status: 'published' | 'forthcoming' | 'under-review';
  note?: string;
  doi?: string;
};

export const articles: Article[] = [
  {
    title: 'Relic, Axis, and Adaptation: Selective Symbolic Preservation from the Indian Stūpa to the East Asian Pagoda',
    venue: '남아시아연구 (Journal of South Asian Studies)',
    volume: '32',
    issue: '2',
    pages: '147–188',
    year: 2026,
    status: 'published',
    doi: '10.21587/jsas.2026.32.2.005',
  },
  {
    title: 'Hybridizing Culture and Linguistics: A Case Study of K-Dramas’ Impact in India',
    venue: 'The Myanmar Journal',
    coauthors: 'With Santosh Kumar Ranjan',
    volume: '11',
    issue: '1',
    pages: '165–188',
    year: 2024,
    status: 'published',
  },
  {
    title: 'Korean Heritage and Cultural Programming: A Content Analysis of the Korean Cultural Centre India, 2012–2026',
    venue: 'K-Heritage Review',
    coauthors: 'With Santosh Kumar Ranjan',
    year: 2026,
    status: 'forthcoming',
    note: 'December 2026',
  },
];

export const venueLine = (a: Article): string =>
  `${a.coauthors ? a.coauthors + '. ' : ''}<em>${a.venue}</em>${a.volume ? ` ${a.volume}` : ''}${a.issue ? `, no. ${a.issue}` : ''} (${a.year})${a.pages ? `: ${a.pages}` : ''}.${a.doi ? ` <a href="https://doi.org/${a.doi}">https://doi.org/${a.doi}</a>.` : ''}${a.status === 'forthcoming' ? ' Forthcoming.' : ''}`;

export const byStatus = (status: Article['status']) => articles.filter((a) => a.status === status);
