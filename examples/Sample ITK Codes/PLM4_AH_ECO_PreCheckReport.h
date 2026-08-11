#pragma once
#include "PLM4_WFHandlers.h"
#include "PLM4_Register_Handlers.h"
#include<tccore/tctype.h>
# include <tcinit/tcinit.h>
#include <vector>
#include "PLM4_WF_CommonFunctions.h"
#ifdef __cplusplus
extern "C" {
#endif // __cplusplus

	extern PLM4WFHANDLERS_API int PLM4_AH_ECO_PreCheckReport(EPM_action_message_t msg);
	int GetCurrentDateTimeStamp(char** pszDateTimeStamp);
	int GetEmptyDescriptionItems(tag_t targetObj, char** emptyDescItems);
	int GetEmptyDispositionItems(tag_t targetObj, char** emptyDispositionItems);
	bool hasUGData(tag_t designObj);
	int GetEmptyMaterialItems(tag_t targetObj, char** emptyMaterialItems);
	int GetCheckResultItems(tag_t targetObj, char** invalidCheckItems);
	int createTextDataset(char* txt_file_name, 	char* dataset_name,	tag_t* dataset_tag );
	int GetEmptyDesignWeightItems(tag_t targetObj, char** emptyDesignWeightItems);
	
	int GetEmptySupplyOrderNumItems(tag_t targetObj, char** emptySupplyOrderNumItems);
	int GetInvalidZukenECOValItems(tag_t targetObj, char** invalidZukenECOValItems);
	int GetCheckedOutItems(tag_t targetObj, char** checkedOutItems);
	
	int GetDesignAuthorityMismatchedItems(tag_t targetObj, char** designAuthorityMismatchItems);
	
	int CheckItemsKTGClassified(tag_t targetObj, char** ktgClassificationItems);
	int CheckBOMValidations(tag_t targetObj, char** bomValidationResults);
	bool precheckDesignHasRequiredStatusIfAuxGeomYes(tag_t bomChildTag, char* bomChildStatusName, const char* reqObjectType, const char* reqStatus);
	int CheckPartsInSubVersionWF(tag_t targetObj, char** partsInSubVersionWF);
	bool preCheckIfPrevRevIsInValidStatus(tag_t obj, const char* releaseStatus);
	int GetCollectionDrawingIssues(tag_t targetObj, char** collectionDrawingIssues);
	int GetOutdatedUGPartItems(tag_t targetObj, char** outdatedUGPartItems);
	int checkForReplacePartNumOrRawPartNumExist(tag_t targetObj, char** missingRefPartItems);
	int checkForUpdatedWeightChecks(tag_t targetObj, char** updatedWeightCheckItems);
	int checkForRevisionDescTranslation(tag_t targetObject, char** revDescTranslationItems);
	int GetEmptyDesignDeptItems(tag_t targetObj, char** emptyDesignDeptItems);
	int CheckPartsForInitialPPAPValue(tag_t targetObj, char** emptyPPAPItems);
#ifdef __cplusplus
}
#endif
