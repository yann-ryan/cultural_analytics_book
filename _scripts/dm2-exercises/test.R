suppressMessages({library(dplyr);library(tidyr);library(readr);library(stringr);library(ggplot2);library(sf);library(rnaturalearth);library(gradethis);library(jsonlite)})
setwd(tempdir())
tests <- fromJSON(commandArgs(TRUE)[1], simplifyDataFrame = FALSE)
run <- function(t, code) {
  ex <- mock_this_exercise(.user_code = !!code, .solution_code = !!t$solution, setup_exercise = !!t$setup)
  g <- eval(parse(text = t$check))
  r <- tryCatch(g(ex), error = function(e) paste("ERROR:", conditionMessage(e)))
  if (is.character(r)) r else paste(if (isTRUE(r$correct)) "PASS" else "FAIL", "-", r$message)
}
only <- as.integer(commandArgs(TRUE)[-1])
for (t in tests) {
  if (length(only) && !t$id %in% only) next
  cat("== ex", t$id, "\n")
  cat(" solution:", run(t, t$solution), "\n")
  if (nzchar(trimws(t$starter))) cat(" starter :", substr(run(t, t$starter), 1, 200), "\n")
  for (w in t$wrong) cat(" wrong   :", substr(run(t, w), 1, 200), "\n")
  for (w in t$right) cat(" alt     :", substr(run(t, w), 1, 200), "\n")
}
