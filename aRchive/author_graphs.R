library(readr)
library(dplyr)
library(igraph)
library(openalexR)
library(rcrossref)
library(purrr)

options(openalexR.apikey = "XWAj8b8GNs3RNk8S25ikB3")

drop_articles <- readr::read_csv('data/raw/article_vetting.csv')

ubcAuthors <- data.frame(
  id = c("A5013261223", "A5073166765", "A5103913057", "A5054670630"),
  name = c("Marina A G Von, Keyserlingk", "Daniel M Weary", "Leluo L Guan", "Ronaldo L A Cerri"),
  year = c(2002, 1997, 2024, 2011),
  stringsAsFactors = FALSE)

coauthors <- list()
coauth_table <- list()
funders <- list()

cl <- 1
ct <- 1

for(i in 1:nrow(ubcAuthors)) {
  output <- oa_fetch(entity="works", author.id = ubcAuthors$id[i],
                     #from_publication_date = paste0(ubcAuthors$year[i], "-01-01"),
                     output = "list")
  for(j in output) {
    paper_id <- j$id %||% NA
    paper_title <- j$title %||% NA
    journal <- j$primary_location$raw_source_name %||% NA
    doi <- j$primary_location$doi %||% NA
    if(!is.na(doi)){
      citation <- cr_cn(doi, format="text", "apa")
    } else {
      citation <- NA
    }
    publication_year <- j$publication_year %||% NA
    author_ids <- lapply(j$authorships, function(x)x$author$id %||% NA) %>% unlist()

    countries <- lapply(j$authorships, function(x){
      if(length(x$countries) > 0) {
        return(x$countries[[1]] %||% NA)
        } else {
          return(NA)
        }
      }) %>% unlist()

    institutions <- lapply(j$authorships, function(x){
      if(length(x$institutions) > 0) {
        return(x$institutions[[1]]$display_name %||% NA)
      } else {
        return(NA)
      }
    }) %>% unlist()

    in_drops <- (doi %in% drop_articles$doi) || paper_title %in% drop_articles$title

    if(any(paste0("https://openalex.org/", ubcAuthors$id) %in% author_ids) & !in_drops) {
      vertices <- data.frame(id = author_ids,
                             country = countries,
                             institutions = institutions,
                             year = publication_year,
                             journal = journal,
                             title = paper_title,
                             citation = citation %||% NA,
                             doi = doi,
                             ubc_author = ubcAuthors$id[i],
                             stringsAsFactors = FALSE) %>%
        filter(!is.na(id)) %>%
        distinct(ubc_author, id, .keep_all=TRUE)
      rows <- data.frame(expand.grid(a = vertices$id, b = vertices$id), stringsAsFactors = FALSE) %>%
        distinct(a,b)
      new_graph <- graph_from_data_frame(rows, directed = FALSE, vertices = vertices) %>% igraph::simplify()
      funders[[cl]] <- lapply(j$funders, function(x) x$display_name %||% NA)
      coauthors[[cl]] <- new_graph
      coauth_table[[ct]] <- vertices
      cl <- ct <- cl + 1
    }
  }
}

reduce_union <- function(x, y) {
  if(is.null(x)) {
    return(y)
  }
  if(is.null(y)) {
    return(x)
  }
  # return(union(x, y))
}

final <- purrr::reduce(.x = coauthors, .f = reduce_union)

vertices <- coauth_table %>% bind_rows() %>%
#  filter(!is.na(country)) %>%
  distinct(id, .keep_all = TRUE)

articles <- coauth_table %>% bind_rows() %>%
  distinct(year, title, doi, .keep_all = TRUE)

canadians <- vertices %>% filter(country == "CA")

ubc_researcher <- vertex.attributes(final)$name %in% paste0("https://openalex.org/", ubcAuthors$id)
canada_researcher <- vertex.attributes(final)$name %in% canadians$id

vertex_color <- ifelse(canada_researcher, "#9B1B30", "#457D9B")

vertex_size <-  ifelse(vertex.attributes(final)$name %in% paste0("https://openalex.org/", ubcAuthors$id), 12, 4)

plot(final,
     vertex.size = vertex_size,
     vertex.color = vertex_color,
     vertex.label = NA,
     edge.color = "#cfecf7",
     layout = layout_with_lgl)

# Split into One graph all collaborations, Canada vs International (coloring)
#  * Lines with consistent coloring
# One graph with Leluo since UBC as same
# One graph/figure with countries colored by collaboration scale


plot(clean_graph,
     vertex.size = vertex_size,
     vertex.label = NA,
     vertex.color = vertex_color,
     edge.color = rgb(.5, 0, 0, .05),
     layout = layout_with_kk)

grants = grants[!is.na(grants)]
