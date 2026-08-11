#pragma once
#include "PLM4_WFHandlers.h"
#include "PLM4_WF_CommonFunctions.h"
#include <vector>


#define TARGET "target"
#define REFERENCE "reference"
#define OBJECTSTRING "object_string"
#define DELIMITER ","
#define DocumentedBy "PLM4_Documented_By"
#define RepresentedFor "TC_Is_Represented_By"
#define Design_Quality_Check "plm4_check_result"


#ifdef __cplusplus
extern "C" {
#endif // __cplusplus

	extern PLM4WFHANDLERS_API EPM_decision_t PLM4_RH_PS_Validations(EPM_rule_message_t message);
	

#ifdef __cplusplus
}
#endif
