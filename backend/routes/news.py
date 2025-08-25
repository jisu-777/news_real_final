from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
import os
import requests
import feedparser
from datetime import datetime
from loguru import logger
import html  # HTML 엔티티 디코딩을 위한 모듈 추가

news_bp = Blueprint('news', __name__)

def decode_html_entities(text):
    """HTML 엔티티를 디코딩하는 함수"""
    if not text:
        return text
    
    try:
        # HTML 엔티티 디코딩 (예: &nbsp; -> 공백)
        decoded = html.unescape(text)
        return decoded
    except Exception as e:
        logger.debug(f"HTML 엔티티 디코딩 실패: {str(e)}")
        return text

def clean_text_content(text):
    """텍스트 내용을 정리하는 함수"""
    if not text:
        return text
    
    try:
        # HTML 엔티티 디코딩
        text = decode_html_entities(text)
        
        # HTML 태그 제거
        import re
        text = re.sub(r'<[^>]+>', '', text)
        
        # 연속된 공백 제거 및 정리
        text = re.sub(r'\s+', ' ', text)
        text = text.strip()
        
        return text
    except Exception as e:
        logger.debug(f"텍스트 정리 실패: {str(e)}")
        return text

def fetch_google_news_rss():
    """구글 뉴스 RSS에서 뉴스 수집"""
    try:
        # 구글 뉴스 RSS 피드 URL (한국 뉴스)
        rss_url = "https://news.google.com/rss?hl=ko&gl=KR&ceid=KR:ko"
        
        # RSS 피드 파싱
        feed = feedparser.parse(rss_url)
        
        news_items = []
        for entry in feed.entries[:20]:  # 최대 20개 뉴스
            # 발행일 파싱 - 여러 방법으로 시도
            published_date = datetime.now().isoformat()
            
            # 1. published_parsed 시도
            if hasattr(entry, 'published_parsed') and entry.published_parsed:
                try:
                    published_date = datetime(*entry.published_parsed[:6]).isoformat()
                except:
                    pass
            
            # 2. updated_parsed 시도
            if published_date == datetime.now().isoformat() and hasattr(entry, 'updated_parsed') and entry.updated_parsed:
                try:
                    published_date = datetime(*entry.updated_parsed[:6]).isoformat()
                except:
                    pass
            
            # 3. published 시도 (문자열)
            if published_date == datetime.now().isoformat() and hasattr(entry, 'published'):
                try:
                    # 다양한 날짜 형식 파싱 시도
                    date_str = entry.published
                    for fmt in ['%a, %d %b %Y %H:%M:%S %Z', '%a, %d %b %Y %H:%M:%S %z', '%Y-%m-%dT%H:%M:%SZ']:
                        try:
                            parsed_date = datetime.strptime(date_str, fmt)
                            published_date = parsed_date.isoformat()
                            break
                        except:
                            continue
                except:
                    pass
            
            # 본문 내용 추출 - 더 정확한 방법
            content = ''
            
            # 1. summary 시도
            if hasattr(entry, 'summary') and entry.summary:
                content = entry.summary
            
            # 2. content 시도
            if not content and hasattr(entry, 'content') and entry.content:
                try:
                    if isinstance(entry.content, list) and len(entry.content) > 0:
                        content = entry.content[0].value
                    elif hasattr(entry.content, 'value'):
                        content = entry.content.value
                except:
                    pass
            
            # 3. description 시도
            if not content and hasattr(entry, 'description') and entry.description:
                content = entry.description
            
            # 4. subtitle 시도
            if not content and hasattr(entry, 'subtitle') and entry.subtitle:
                content = entry.subtitle
            
            # 5. 제목을 기본값으로 사용
            if not content:
                content = entry.title
            
            # HTML 태그 제거 및 텍스트 정리
            content = clean_text_content(content)
            
            # 제목도 정리
            title = clean_text_content(entry.title)
            
            # 링크 정리 - 원본 링크 추출
            original_link = entry.link
            
            # 구글 뉴스 링크에서 원본 링크 추출 시도
            if 'news.google.com' in entry.link:
                try:
                    # 1. links 필드에서 alternate 링크 찾기
                    if hasattr(entry, 'links') and entry.links:
                        for link in entry.links:
                            if link.get('rel') == 'alternate' and 'news.google.com' not in link.get('href', ''):
                                original_link = link.get('href', entry.link)
                                break
                    
                    # 2. 구글 뉴스 링크에서 URL 파라미터 추출 시도
                    if original_link == entry.link and 'url=' in entry.link:
                        import urllib.parse
                        parsed_url = urllib.parse.urlparse(entry.link)
                        query_params = urllib.parse.parse_qs(parsed_url.query)
                        if 'url' in query_params:
                            original_link = query_params['url'][0]
                except Exception as e:
                    logger.debug(f"링크 변환 실패: {str(e)}")
                    pass
            
            # 카테고리 분류 (제목 기반)
            category = '일반'
            title_lower = title.lower()
            if any(word in title_lower for word in ['정치', '대통령', '국회', '정부', '민주당', '국민의힘']):
                category = '정치'
            elif any(word in title_lower for word in ['경제', '주식', '금융', '은행', '투자', '부동산', '코스피']):
                category = '경제'
            elif any(word in title_lower for word in ['기술', 'ai', '인공지능', '소프트웨어', 'it', '스마트폰', '반도체']):
                category = '기술'
            elif any(word in title_lower for word in ['사회', '사건', '사고', '범죄', '교통', '교육']):
                category = '사회'
            elif any(word in title_lower for word in ['스포츠', '축구', '야구', '농구', '올림픽', '월드컵']):
                category = '스포츠'
            elif any(word in title_lower for word in ['연예', '영화', '드라마', '가수', '배우', '아이돌']):
                category = '연예'
            
            # 소스 정보 추출
            source = 'Google News'
            if hasattr(entry, 'source') and entry.source:
                if hasattr(entry.source, 'title'):
                    source = entry.source.title
                elif isinstance(entry.source, str):
                    source = entry.source
            
            # 작성자 정보 추출
            author = ''
            if hasattr(entry, 'author') and entry.author:
                author = entry.author
            elif hasattr(entry, 'author_detail') and entry.author_detail:
                if hasattr(entry.author_detail, 'name'):
                    author = entry.author_detail.name
            
            news_item = {
                'id': len(news_items) + 1,
                'title': title,  # 정리된 제목 사용
                'summary': content[:300] + '...' if len(content) > 300 else content,
                'full_content': content,
                'link': original_link,
                'google_link': entry.link,
                'published_at': published_date,
                'source': source,
                'category': category,
                'author': author,
                'tags': getattr(entry, 'tags', [])
            }
            news_items.append(news_item)
        
        return news_items
        
    except Exception as e:
        logger.error(f"구글 뉴스 RSS 수집 오류: {str(e)}")
        return []

@news_bp.route('/collect', methods=['POST'])
def collect_news():
    """뉴스 수집 실행"""
    try:
        news_items = fetch_google_news_rss()
        
        if not news_items:
            return jsonify({'error': '뉴스를 수집할 수 없습니다'}), 500
        
        return jsonify({
            'message': f'{len(news_items)}개의 뉴스를 수집했습니다',
            'news': news_items,
            'total': len(news_items)
        }), 200
        
    except Exception as e:
        logger.error(f"뉴스 수집 오류: {str(e)}")
        return jsonify({'error': '뉴스 수집에 실패했습니다'}), 500

@news_bp.route('/latest', methods=['GET'])
def get_latest_news():
    """최신 뉴스 조회"""
    try:
        # 구글 뉴스에서 실시간으로 수집
        news_items = fetch_google_news_rss()
        
        if not news_items:
            # 실패 시 임시 데이터 반환
            news_items = [
                {
                    'id': 1,
                    'title': 'AI 기술의 발전과 미래',
                    'summary': '인공지능 기술이 빠르게 발전하고 있으며, 다양한 분야에서 활용되고 있습니다.',
                    'published_at': '2024-01-15T10:00:00Z',
                    'source': 'TechNews',
                    'link': '#',
                    'category': '기술'
                },
                {
                    'id': 2,
                    'title': '클라우드 컴퓨팅 트렌드',
                    'summary': '클라우드 컴퓨팅 시장이 지속적으로 성장하고 있습니다.',
                    'published_at': '2024-01-14T15:30:00Z',
                    'source': 'CloudWeekly',
                    'link': '#',
                    'category': '기술'
                }
            ]
        
        return jsonify({
            'news': news_items,
            'total': len(news_items)
        }), 200
        
    except Exception as e:
        logger.error(f"뉴스 조회 오류: {str(e)}")
        return jsonify({'error': '뉴스를 불러올 수 없습니다'}), 500

@news_bp.route('/search', methods=['GET'])
def search_news():
    """뉴스 검색"""
    try:
        query = request.args.get('q', '')
        if not query:
            return jsonify({'error': '검색어를 입력해주세요'}), 400
            
        # 구글 뉴스에서 검색
        search_url = f"https://news.google.com/rss/search?q={query}&hl=ko&gl=KR&ceid=KR:ko"
        feed = feedparser.parse(search_url)
        
        search_results = []
        for entry in feed.entries[:15]:  # 최대 15개 검색 결과
            # 발행일 파싱 - 여러 방법으로 시도
            published_date = datetime.now().isoformat()
            
            # 1. published_parsed 시도
            if hasattr(entry, 'published_parsed') and entry.published_parsed:
                try:
                    published_date = datetime(*entry.published_parsed[:6]).isoformat()
                except:
                    pass
            
            # 2. updated_parsed 시도
            if published_date == datetime.now().isoformat() and hasattr(entry, 'updated_parsed') and entry.updated_parsed:
                try:
                    published_date = datetime(*entry.updated_parsed[:6]).isoformat()
                except:
                    pass
            
            # 3. published 시도 (문자열)
            if published_date == datetime.now().isoformat() and hasattr(entry, 'published'):
                try:
                    date_str = entry.published
                    for fmt in ['%a, %d %b %Y %H:%M:%S %Z', '%a, %d %b %Y %H:%M:%S %z', '%Y-%m-%dT%H:%M:%SZ']:
                        try:
                            parsed_date = datetime.strptime(date_str, fmt)
                            published_date = parsed_date.isoformat()
                            break
                        except:
                            continue
                except:
                    pass
            
            # 본문 내용 추출 - 더 정확한 방법
            content = ''
            
            # 1. summary 시도
            if hasattr(entry, 'summary') and entry.summary:
                content = entry.summary
            
            # 2. content 시도
            if not content and hasattr(entry, 'content') and entry.content:
                try:
                    if isinstance(entry.content, list) and len(entry.content) > 0:
                        content = entry.content[0].value
                    elif hasattr(entry.content, 'value'):
                        content = entry.content.value
                except:
                    pass
            
            # 3. description 시도
            if not content and hasattr(entry, 'description') and entry.description:
                content = entry.description
            
            # 4. subtitle 시도
            if not content and hasattr(entry, 'subtitle') and entry.subtitle:
                content = entry.subtitle
            
            # 5. 제목을 기본값으로 사용
            if not content:
                content = entry.title
            
            # HTML 태그 제거 및 텍스트 정리
            content = clean_text_content(content)
            
            # 제목도 정리
            title = clean_text_content(entry.title)
            
            # 링크 정리 - 원본 링크 추출
            original_link = entry.link
            
            # 구글 뉴스 링크에서 원본 링크 추출 시도
            if 'news.google.com' in entry.link:
                try:
                    # 1. links 필드에서 alternate 링크 찾기
                    if hasattr(entry, 'links') and entry.links:
                        for link in entry.links:
                            if link.get('rel') == 'alternate' and 'news.google.com' not in link.get('href', ''):
                                original_link = link.get('href', entry.link)
                                break
                    
                    # 2. 구글 뉴스 링크에서 URL 파라미터 추출 시도
                    if original_link == entry.link and 'url=' in entry.link:
                        import urllib.parse
                        parsed_url = urllib.parse.urlparse(entry.link)
                        query_params = urllib.parse.parse_qs(parsed_url.query)
                        if 'url' in query_params:
                            original_link = query_params['url'][0]
                except Exception as e:
                    logger.debug(f"링크 변환 실패: {str(e)}")
                    pass
            
            # 카테고리 분류 (제목 기반)
            category = '검색결과'
            title_lower = title.lower()
            if any(word in title_lower for word in ['정치', '대통령', '국회', '정부', '민주당', '국민의힘']):
                category = '정치'
            elif any(word in title_lower for word in ['경제', '주식', '금융', '은행', '투자', '부동산', '코스피']):
                category = '경제'
            elif any(word in title_lower for word in ['기술', 'ai', '인공지능', '소프트웨어', 'it', '스마트폰', '반도체']):
                category = '기술'
            elif any(word in title_lower for word in ['사회', '사건', '사고', '범죄', '교통', '교육']):
                category = '사회'
            elif any(word in title_lower for word in ['스포츠', '축구', '야구', '농구', '올림픽', '월드컵']):
                category = '스포츠'
            elif any(word in title_lower for word in ['연예', '영화', '드라마', '가수', '배우', '아이돌']):
                category = '연예'
            
            # 소스 정보 추출
            source = 'Google News'
            if hasattr(entry, 'source') and entry.source:
                if hasattr(entry.source, 'title'):
                    source = entry.source.title
                elif isinstance(entry.source, str):
                    source = entry.source
            
            # 작성자 정보 추출
            author = ''
            if hasattr(entry, 'author') and entry.author:
                author = entry.author
            elif hasattr(entry, 'author_detail') and entry.author_detail:
                if hasattr(entry.author_detail, 'name'):
                    author = entry.author_detail.name
            
            result_item = {
                'id': len(search_results) + 1,
                'title': title,  # 정리된 제목 사용
                'summary': content[:300] + '...' if len(content) > 300 else content,
                'full_content': content,
                'link': original_link,
                'google_link': entry.link,
                'published_at': published_date,
                'source': source,
                'category': category,
                'author': author,
                'tags': getattr(entry, 'tags', [])
            }
            search_results.append(result_item)
        
        return jsonify({
            'results': search_results,
            'query': query,
            'total': len(search_results)
        }), 200
        
    except Exception as e:
        logger.error(f"뉴스 검색 오류: {str(e)}")
        return jsonify({'error': '검색에 실패했습니다'}), 500

@news_bp.route('/category/<category>', methods=['GET'])
def get_news_by_category(category):
    """카테고리별 뉴스 조회"""
    try:
        # 구글 뉴스에서 실시간으로 수집
        news_items = fetch_google_news_rss()
        
        if not news_items:
            return jsonify({'error': '뉴스를 불러올 수 없습니다'}), 500
        
        # 카테고리 필터링
        if category.lower() != '전체':
            filtered_news = [item for item in news_items if item['category'] == category]
        else:
            filtered_news = news_items
        
        return jsonify({
            'news': filtered_news,
            'category': category,
            'total': len(filtered_news)
        }), 200
        
    except Exception as e:
        logger.error(f"카테고리별 뉴스 조회 오류: {str(e)}")
        return jsonify({'error': '뉴스를 불러올 수 없습니다'}), 500

@news_bp.route('/categories', methods=['GET'])
def get_categories():
    """사용 가능한 카테고리 목록 조회"""
    try:
        categories = [
            {'id': '전체', 'name': '전체', 'count': 0},
            {'id': '정치', 'name': '정치', 'count': 0},
            {'id': '경제', 'name': '경제', 'count': 0},
            {'id': '기술', 'name': '기술', 'count': 0},
            {'id': '사회', 'name': '사회', 'count': 0},
            {'id': '스포츠', 'name': '스포츠', 'count': 0},
            {'id': '연예', 'name': '연예', 'count': 0}
        ]
        
        # 최신 뉴스에서 카테고리별 개수 계산
        news_items = fetch_google_news_rss()
        if news_items:
            category_counts = {}
            for item in news_items:
                cat = item['category']
                category_counts[cat] = category_counts.get(cat, 0) + 1
            
            # 카테고리별 개수 업데이트
            for cat in categories:
                if cat['id'] in category_counts:
                    cat['count'] = category_counts[cat['id']]
                elif cat['id'] == '전체':
                    cat['count'] = len(news_items)
        
        return jsonify({
            'categories': categories
        }), 200
        
    except Exception as e:
        logger.error(f"카테고리 목록 조회 오류: {str(e)}")
        return jsonify({'error': '카테고리를 불러올 수 없습니다'}), 500
