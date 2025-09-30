from backend.common.pagination.domains import PaginationSpecs


def parse_request_pagination_specs(request) -> PaginationSpecs:
    specs = request.data.get("pagination_specs", {})
    return PaginationSpecs(
        curr_page=specs.get("page_index"), per_page=specs.get("per_page")
    )
