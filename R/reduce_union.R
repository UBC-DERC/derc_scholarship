#' @title Reduce Paper Graphs
#' @description For a list of graphs generated for publications, reduce
#' to a single graph using \code{igraph::union()}
#' @param x list A list of igraph graphs.
#' @importFrom purrr reduce is_list
#' @importFrom igraph union
#' @return igraph A single igraph object.
#' @export
reduce_graph <- function(x) {
  assertthat::assert_that(is_list(x), msg="x must be a valid list object.")
  assertthat::assert_that(all(sapply(x, function(x) class(x) == "igraph")),
                          msg = "All list elements must be igraph graphs.")

  reduce_union <- function(x, y) {
    if(is.null(x)) {
      return(y)
    }
    if(is.null(y)) {
      return(x)
    }
    return(union(x, y))
  }
  return(purrr::reduce(.x = x, .f = reduce_union) %>% simplify())
}
