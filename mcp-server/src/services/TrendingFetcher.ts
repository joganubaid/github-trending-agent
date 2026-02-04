import axios from 'axios';
import * as cheerio from 'cheerio';
import { logger } from '../utils/logger.js';

export interface TrendingRepo {
  name: string;
  url: string;
  description: string;
  language: string;
  starsToday: string;
  totalStars: string;
  forks: string;
  fetchedAt: string;
}

export interface FetchOptions {
  language?: string;
  since?: 'daily' | 'weekly' | 'monthly';
  keywords?: string[];
  checkHistory?: boolean;
}

export class TrendingFetcher {
  private baseUrl = 'https://github.com/trending';

  async fetch(options: FetchOptions = {}): Promise<TrendingRepo[]> {
    const { language, since = 'daily', keywords } = options;
    
    let url = this.baseUrl;
    if (language) {
      url += `/${language}`;
    }
    url += `?since=${since}`;

    logger.info(`Fetching from: ${url}`);

    try {
      const response = await axios.get(url, {
        headers: {
          'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
        },
      });

      const $ = cheerio.load(response.data);
      const repos: TrendingRepo[] = [];

      $('article.Box-row').each((_, element) => {
        const $el = $(element);
        
        // Get repo name
        const h2 = $el.find('h2.h3');
        const repoLink = h2.find('a');
        const repoName = repoLink.attr('href')?.replace('/', '') || '';
        
        if (!repoName) return;

        // Get description
        const description = $el.find('p.col-9').text().trim() || 'No description';

        // Get language
        const language = $el.find('span[itemprop="programmingLanguage"]').text().trim() || 'Unknown';

        // Get stars today
        const starsToday = $el.find('span.d-inline-block.float-sm-right').text().trim() || '0';

        // Get total stars
        const totalStars = $el.find('svg.octicon-star').parent().text().trim() || '0';

        // Get forks
        const forks = $el.find('svg.octicon-repo-forked').parent().text().trim() || '0';

        const repo: TrendingRepo = {
          name: repoName,
          url: `https://github.com/${repoName}`,
          description,
          language,
          starsToday,
          totalStars,
          forks,
          fetchedAt: new Date().toISOString(),
        };

        // Filter by keywords if provided
        if (keywords && keywords.length > 0) {
          const searchText = `${repoName} ${description}`.toLowerCase();
          if (keywords.some(keyword => searchText.includes(keyword.toLowerCase()))) {
            repos.push(repo);
          }
        } else {
          repos.push(repo);
        }
      });

      logger.info(`Found ${repos.length} trending repos`);
      return repos;
    } catch (error) {
      logger.error('Error fetching trending repos', error);
      throw new Error(`Failed to fetch trending repos: ${error}`);
    }
  }
}
