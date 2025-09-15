# Data Loading API Documentation

The NLWeb application now includes a RESTful API for loading and managing data without using command-line tools.

## Endpoints

### POST /load-data
Load data from JSON payload into the vector database.

**Request:**
```json
{
  "site_name": "Tech-News",
  "content_type": "jsonld|json|rss|csv",
  "data": [...] or "...",
  "options": {
    "batch_size": 100,
    "delete_existing": false,
    "force_recompute": false,
    "database": null
  }
}
```

**Response:**
```json
{
  "success": true,
  "documents_loaded": 5,
  "site_name": "Tech-News",
  "content_type": "jsonld",
  "message": "Successfully loaded 5 documents into site 'Tech-News'"
}
```

### DELETE /site/{site_name}
Delete all documents for a specific site.

**Request:**
```bash
curl -X DELETE "http://localhost:8000/site/Tech-News"
```

**Response:**
```json
{
  "success": true,
  "documents_deleted": 5,
  "site_name": "Tech-News",
  "message": "Successfully deleted 5 documents from site 'Tech-News'"
}
```

## Supported Content Types

### 1. JSON-LD (content_type: "jsonld")
Schema.org structured data as array of objects:
```json
{
  "site_name": "News-Site",
  "content_type": "jsonld",
  "data": [
    {
      "@context": "https://schema.org",
      "@type": "NewsArticle",
      "headline": "AI Breakthrough",
      "description": "...",
      "datePublished": "2025-09-15T10:00:00Z",
      "author": {"@type": "Person", "name": "John Doe"},
      "url": "https://example.com/article"
    }
  ]
}
```

### 2. JSON (content_type: "json")
Plain JSON objects as array:
```json
{
  "site_name": "General-Data",
  "content_type": "json",
  "data": [
    {
      "title": "Sample Article",
      "content": "Article content here",
      "category": "Technology"
    }
  ]
}
```

### 3. RSS (content_type: "rss")
RSS XML content as string:
```json
{
  "site_name": "RSS-Feed",
  "content_type": "rss",
  "data": "<?xml version=\"1.0\"?><rss version=\"2.0\">...</rss>"
}
```

### 4. CSV (content_type: "csv")
CSV data as array of objects:
```json
{
  "site_name": "CSV-Data",
  "content_type": "csv",
  "data": [
    {
      "title": "Article 1",
      "content": "Content 1",
      "category": "Tech"
    },
    {
      "title": "Article 2", 
      "content": "Content 2",
      "category": "Science"
    }
  ]
}
```

## Examples

### Load Tech News Articles
```bash
curl -X POST "http://localhost:8000/load-data" \
  -H "Content-Type: application/json" \
  -d '{
    "site_name": "TechCrunch",
    "content_type": "jsonld",
    "data": [
      {
        "@context": "https://schema.org",
        "@type": "NewsArticle",
        "headline": "New AI Model Released",
        "description": "Revolutionary AI model changes the game",
        "datePublished": "2025-09-15T12:00:00Z",
        "author": {"@type": "Person", "name": "Tech Reporter"},
        "url": "https://techcrunch.com/ai-model"
      }
    ]
  }'
```

### Load Product Data
```bash
curl -X POST "http://localhost:8000/load-data" \
  -H "Content-Type: application/json" \
  -d '{
    "site_name": "Product-Catalog",
    "content_type": "json",
    "data": [
      {
        "product_name": "Smart Phone X",
        "description": "Latest smartphone with AI features",
        "price": "$999",
        "category": "Electronics"
      }
    ]
  }'
```

### Delete Site Data
```bash
curl -X DELETE "http://localhost:8000/site/TechCrunch"
```

## Error Handling

The API returns appropriate HTTP status codes:
- **200**: Success
- **400**: Bad Request (validation errors)
- **500**: Internal Server Error

Error response format:
```json
{
  "success": false,
  "error": "Missing required field: site_name"
}
```
