from mColorsAndChars import \
    COLOR_DIM, \
    COLOR_INFO, \
    COLOR_NORMAL;

def faxListOutput(
  asData,
  sAndOr,
  a0sImportantData = None,
  uImportantDataColor = COLOR_INFO,
  uNonImportantDataColor = COLOR_DIM,
  uNormalColor = COLOR_NORMAL, \
):
  assert len(asData) > 0, \
      "faxListOutput requires at least one data item to output!";
  for s in asData:
    assert isinstance(s, str), "asData must contain only string found %s:%s" % (type(s), s);
  if a0sImportantData is not None:
    for s in a0sImportantData:
      assert isinstance(s, str), "a0sImportantData must contain only string found %s:%s" % (type(s), s);

  def faxPotentiallyColoredData(sData):
    if a0sImportantData is None or sData in a0sImportantData:
      return [uImportantDataColor, sData, uNormalColor];
    return [uNonImportantDataColor, sData, uNormalColor];

  if len(asData) == 1:
    axOutput = faxPotentiallyColoredData(asData[0]);
  elif len(asData) == 2:
    axOutput = (
      faxPotentiallyColoredData(asData[0]) +
      [" %s " % sAndOr] +
      faxPotentiallyColoredData(asData[1])
    );
  else:
    axOutput = [];
    for sData in asData[:-1]:
      axOutput += faxPotentiallyColoredData(sData) + [", "];
    axOutput += ["%s " % sAndOr] + faxPotentiallyColoredData(asData[-1]);
  return axOutput;
