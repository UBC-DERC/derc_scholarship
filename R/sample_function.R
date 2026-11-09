#' @title A sample function to get you started
#' @name sample_function
#' @author Simon Goring \email{ simon.goring@ubc.ca }
#' @importFrom assertthat assert_that is.number
#' @param x integer A number of your choosing.
#' @returns True/False
#' @description A simple function to show how to use the
#'   package development tools for R as part of a project.
#' @md
#' @export
sample_function <- function(x = NA) {
  assert_that(is.number(x), msg = "The value passed must be numeric.")
  if (x == 1) {
    return(TRUE)
  } else {
    return(FALSE)
  }
}
