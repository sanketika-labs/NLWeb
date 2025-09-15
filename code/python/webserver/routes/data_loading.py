"""Data loading routes for aiohttp server"""

from aiohttp import web
import logging
import json
from typing import Dict, Any

# Fix import path for the service
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from webserver.services.data_loading_service import DataLoadingService

logger = logging.getLogger(__name__)


def setup_data_loading_routes(app: web.Application):
    """Setup data loading routes"""
    app.router.add_post('/load-data', load_data_handler)
    app.router.add_delete('/site/{site_name}', delete_site_handler)


async def load_data_handler(request: web.Request) -> web.Response:
    """
    Handle POST /load-data endpoint for loading data from payloads
    
    Expected payload:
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
    """
    try:
        # Parse request body
        if request.content_type == 'application/json':
            payload = await request.json()
        else:
            return web.json_response(
                {
                    "success": False,
                    "error": "Content-Type must be application/json"
                },
                status=400
            )

        # Validate required fields
        required_fields = ['site_name', 'content_type', 'data']
        for field in required_fields:
            if field not in payload:
                return web.json_response(
                    {
                        "success": False,
                        "error": f"Missing required field: {field}"
                    },
                    status=400
                )

        site_name = payload['site_name']
        content_type = payload['content_type']
        data = payload['data']
        options = payload.get('options', {})

        # Validate content_type
        supported_types = ['jsonld', 'json', 'rss', 'csv']
        if content_type not in supported_types:
            return web.json_response(
                {
                    "success": False,
                    "error": f"Unsupported content_type. Must be one of: {supported_types}"
                },
                status=400
            )

        # Validate data format based on content_type
        if content_type in ['jsonld', 'json', 'csv']:
            if not isinstance(data, list):
                return web.json_response(
                    {
                        "success": False,
                        "error": f"For content_type '{content_type}', data must be an array"
                    },
                    status=400
                )
        elif content_type == 'rss':
            if not isinstance(data, str):
                return web.json_response(
                    {
                        "success": False,
                        "error": "For content_type 'rss', data must be a string"
                    },
                    status=400
                )

        logger.info(f"Loading {content_type} data for site '{site_name}' ({len(data) if isinstance(data, list) else 'RSS'} items)")

        # Call the data loading service
        documents_loaded = await DataLoadingService.load_data_from_payload(
            site_name=site_name,
            content_type=content_type,
            data=data,
            **options
        )

        # Return success response
        return web.json_response({
            "success": True,
            "documents_loaded": documents_loaded,
            "site_name": site_name,
            "content_type": content_type,
            "message": f"Successfully loaded {documents_loaded} documents into site '{site_name}'"
        })

    except Exception as e:
        logger.error(f"Error in load_data_handler: {str(e)}", exc_info=True)
        return web.json_response(
            {
                "success": False,
                "error": str(e)
            },
            status=500
        )


async def delete_site_handler(request: web.Request) -> web.Response:
    """
    Handle DELETE /site/{site_name} endpoint for deleting all data for a site
    """
    try:
        site_name = request.match_info['site_name']

        # Get optional database parameter from query string
        database = request.query.get('database')

        logger.info(f"Deleting all data for site '{site_name}'")

        # Call the data loading service
        documents_deleted = await DataLoadingService.delete_site_data(
            site_name=site_name,
            database=database
        )

        # Return success response
        return web.json_response({
            "success": True,
            "documents_deleted": documents_deleted,
            "site_name": site_name,
            "message": f"Successfully deleted {documents_deleted} documents from site '{site_name}'"
        })

    except Exception as e:
        logger.error(f"Error in delete_site_handler: {str(e)}", exc_info=True)
        return web.json_response(
            {
                "success": False,
                "error": str(e)
            },
            status=500
        )
